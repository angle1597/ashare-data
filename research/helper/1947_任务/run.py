"""1887 (engine/episodes/gaps verbatim from 1882; 1887 tail: neither-terminal-gap sync composition, calendar-round vs same-ticket overlap, descriptive only). Original 1882: after 1877 phase offset, gate idle-gap absorption waiting: timing of cash gaps inside divergence episodes vs resync time (descriptive only). Engine + episode definition verbatim from 1872/1877 (anchor reproduction); only gap-timing tail added. Definitions fixed before running: gap between consecutive trades in segment [prev matched anchor]+unmatched+[resync anchor], len=next.ent-prev.ex trading days, idle if len>0; position leading(anchor->first unmatched)/internal(unmatched->unmatched)/terminal(last unmatched->resync anchor)/spanning(no unmatched on that side, anchor->resync anchor); gap appearance=start=prev.ex, gap end=next.ent; timing vs episode first unmatched ent (first) and resync anchor ent (resync): start-first, resync-start, (start-first)/dur. Idle-day gate decomposition over t in [start,end): gate_off=not above[t-1], gate_on_no_cand=above[t-1] and arm cand list[t] is None, cand_present_no_entry otherwise (sealed/pend/skip not subdivided). Censored episodes counted only, excluded from sync-timing stats. No new params, no threshold scan, bins fixed descriptive, no pass claim."""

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
# ================= 1872 tail: resync duration under existing small perturbations =================
print("DEF1872 existing perturbation arms only, no new params: force_any/force_low3/force_st/force_susp (1862 triggers), "
      "stop8/stop12 (1854: close breach ent<t<plan_ex, sell t+1 defer dnS/not-traded), earn_filter (1846: mask & ~loss, loss=PIT pubDate netProfit<0), "
      "pretend_sealed/skip_sealed (1844: buy shuffled-first even if luS / sealed-first no buy no pend). Baseline=62 price3. "
      "Resync: trades matched in order by identical (sym,ent,ex); divergence episode=maximal stretch of unmatched trades between matched trades; "
      "duration_trading_days = next matched ent - first unmatched ent (min of both arms); no later matched trade => censored, lower bound e0-first_unmatched_ent. "
      "Permanent resync = matched trade after last unmatched (suffix identical thereafter). Paths cash-independent: same at all costs, main trace 0.5%.")
EV = {"low3": traded & np.isfinite(RAW) & (RAW<3), "st": ISST.copy(), "susp": ~traded}
EV["any"] = EV["low3"] | EV["st"] | EV["susp"]
dnS_st = dnS | (ISST & traded & (R<=-0.045) & (Cf<=Lf*1.001))
# earnings loss matrix (1846 verbatim construction)
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", dtype={"code": str, "pubDate": str, "statDate": str})
fin["np"] = pd.to_numeric(fin["netProfit"], errors="coerce")
codes = {s: i for i, s in enumerate(syms)}
fin["si"] = fin["code"].str.replace(".", "", regex=False).map(codes)
fin = fin[fin["si"].notna()].copy(); fin["si"] = fin["si"].astype(int)
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
fin["pub_ord"] = np.array([pd.Timestamp(x).toordinal() for x in fin["pubDate"]])
loss = np.zeros((T, N), bool)
for si, g in fin.sort_values(["si", "pub_ord"]).groupby("si"):
    pub = g["pub_ord"].to_numpy(); npv = g["np"].to_numpy(float)
    k = np.searchsorted(pub, day_ord, side="right") - 1; ok = k >= 0
    loss[ok, si] = np.isfinite(npv[k[ok]]) & (npv[k[ok]] < 0)
mask_f = mask & ~loss
cands_f = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask_f[t-1] & traded[t] & elig3[t])[0]
    if len(idx): cands_f[t] = idx
print(f"EARN cands_days_base={sum(c is not None for c in cands[s0:e0])} cands_days_filter={sum(c is not None for c in cands_f[s0:e0])} "
      f"pool_base={sum(len(c) for c in cands[s0:e0] if c is not None)} pool_filter={sum(len(c) for c in cands_f[s0:e0] if c is not None)}")

def run_arm(k, cost, arm, Hd=10):
    trig = arm[6:] if arm.startswith("force_") else None
    thr = {"stop8":0.08, "stop12":0.12}.get(arm)
    cand = cands_f if arm == "earn_filter" else cands
    cash=1.0; hold=-1; ent=0; exd=0; plan_exd=0; pend=-1; pend_sig=-1
    eq=np.zeros(e0-s0+1); trades=[]; cur=None
    force_due=False; stopped=False
    for t in range(s0, e0+1):
        if hold>=0 and trig and not force_due and t-1>ent and EV[trig][t-1,hold]:
            force_due=True
        sellable = (traded[t,hold] and not (dnS_st[t,hold] if trig else dnS[t,hold])) if hold>=0 else False
        if hold>=0 and (t>=exd or force_due) and (sellable or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost)
            cur.update(ex=t, ex_date=days[t], r=float(r)); trades.append(cur)
            hold=-1; cur=None; force_due=False; stopped=False
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=plan_exd=t+Hd; force_due=False; stopped=False
                cur=dict(seed=k,i=int(hold),sym=syms[hold],ent=t,ent_date=days[t]); pend=-1
            if cand[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cand[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i] and arm=="pretend_sealed":
                    hold=i; ent=t; exd=plan_exd=t+Hd; force_due=False; stopped=False
                    cur=dict(seed=k,i=int(i),sym=syms[i],ent=t,ent_date=days[t])
                elif luS[t,i]:
                    if arm != "skip_sealed":
                        rest=[x for x in cl[1:] if not luS[t,x]]
                        if rest: pend=rest[0]; pend_sig=t-1
                else:
                    hold=i; ent=t; exd=plan_exd=t+Hd; force_due=False; stopped=False
                    cur=dict(seed=k,i=int(i),sym=syms[i],ent=t,ent_date=days[t])
        if thr is not None and hold>=0 and not stopped and ent<t<plan_exd and traded[t,hold]:
            if P[t,hold]/P[ent,hold]-1 <= -thr:
                stopped=True; exd=min(exd,t+1)
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq, trades

ARMS=["baseline","force_any","force_low3","force_st","force_susp","stop8","stop12","earn_filter","pretend_sealed","skip_sealed"]
res={}
for arm in ARMS:
    for cost in [0.0025,0.005,0.01]:
        curves=[]; trs=[]
        for k in range(30):
            eq,tr=run_arm(k,cost,arm); curves.append(eq); trs.append(tr)
        o,fin_,mdd=curve_stats(f"62_{arm}_flat{cost}",np.array(curves),mret)
        print(f"FUNNELRUN {arm} cost={cost} trades_med={np.median([len(x) for x in trs]):.0f} trades_pooled={sum(len(x) for x in trs)}")
        res[(arm,cost)]=(o,fin_,trs)
ANCH={("baseline",0.0025):2.9899,("baseline",0.005):2.3442,("baseline",0.01):1.4380,
      ("force_any",0.0025):2.6763,("force_any",0.005):2.0955,("force_any",0.01):1.2823,
      ("stop8",0.005):1.8504,("stop12",0.005):2.1844,("earn_filter",0.005):2.8828,("pretend_sealed",0.005):1.7985}
for (arm,cost),must in ANCH.items():
    got=res[(arm,cost)][0]['med']
    print(f"ANCHOR {arm} cost={cost} med={got:.4f} must={must} match={abs(got-must)<0.00005}")
if abs(res[("baseline",0.005)][0]['med']-2.3442)>=0.00005: print("STOP baseline anchor"); raise SystemExit(1)
# path cost-invariance spot assert all arms
for arm in ARMS:
    key=lambda c:[[(t['sym'],t['ent'],t['ex']) for t in tr] for tr in res[(arm,c)][2]]
    assert key(0.0025)==key(0.005)==key(0.01), arm
print("COSTINVARIANT trade paths identical across 0.25/0.5/1% all 10 arms: True")

def episodes(base, pert):
    # match identical (sym,ent,ex) in order; entries strictly increasing per arm
    bk={(t['sym'],t['ent'],t['ex']):j for j,t in enumerate(base)}
    matched_b=set(); matched_p=set()
    for j,t in enumerate(pert):
        key=(t['sym'],t['ent'],t['ex'])
        if key in bk: matched_p.add(j); matched_b.add(bk[key])
    eps=[]; i=j=0
    # walk both sequences, grouping unmatched stretches between matched anchors
    anchors=sorted((base[b]['ent'],b,p) for b,p in zip(sorted(matched_b),sorted(matched_p)))
    # verify anchor pairing by ent order is consistent
    prev_b=prev_p=-1
    for ent_a,b,p in anchors+[(None,len(base),len(pert))]:
        ub=base[prev_b+1:b]; up=pert[prev_p+1:p]
        if ub or up:
            first=min([t['ent'] for t in ub+up])
            if ent_a is None:
                eps.append(dict(first=first,first_date=days[first],resync_ent=None,resync_date=None,
                                dur_lb=int(e0-first),censored=True,nb=len(ub),np_=len(up),ub=ub,up=up,prev_b=base[prev_b] if prev_b>=0 else None,prev_p=pert[prev_p] if prev_p>=0 else None,sync_b=None,sync_p=None))
            else:
                eps.append(dict(first=first,first_date=days[first],resync_ent=int(ent_a),resync_date=days[ent_a],
                                dur=int(ent_a-first),cal=int((pd.Timestamp(days[ent_a])-pd.Timestamp(days[first])).days),
                                censored=False,nb=len(ub),np_=len(up),ub=ub,up=up,prev_b=base[prev_b] if prev_b>=0 else None,prev_p=pert[prev_p] if prev_p>=0 else None,sync_b=base[b],sync_p=pert[p]))
        prev_b,prev_p=b,p
    return eps, len(matched_b)

from collections import defaultdict
all_eps=[]
for arm in ARMS[1:]:
    seed_rows=[]
    for k in range(30):
        base=res[("baseline",0.005)][2][k]; pert=res[(arm,0.005)][2][k]
        eps,nmatch=episodes(base,pert)
        for e in eps: e.update(arm=arm,seed=k); all_eps.append(e)
        fin_b=res[("baseline",0.005)][1][k]; fin_p=res[(arm,0.005)][1][k]
        seed_rows.append((k,eps,nmatch,len(base),len(pert),fin_b,fin_p))
        e0d=eps[0] if eps else None
        perm=[e for e in eps if not e['censored']]
        print(f"SEED arm={arm} seed={k} nbase={len(base)} npert={len(pert)} matched={nmatch} n_episodes={len(eps)} "
              f"first_div={e0d['first_date'] if e0d else 'none'} first_resync={e0d['resync_date'] if e0d and not e0d['censored'] else ('censored' if e0d else 'na')} "
              f"first_dur_td={(e0d['dur'] if not e0d['censored'] else 'cens_lb'+str(e0d['dur_lb'])) if e0d else 'na'} "
              f"perm_resync={eps[-1]['resync_date'] if eps and not eps[-1]['censored'] else ('never' if eps else 'na')} "
              f"fin_base={fin_b:.4f} fin_pert={fin_p:.4f} ratio={fin_p/fin_b:.4f}")
    div=[r for r in seed_rows if r[1]]
    durs=np.array([e['dur'] for _,eps,_,_,_,_,_ in seed_rows for e in eps if not e['censored']],float)
    cens=sum(1 for _,eps,_,_,_,_,_ in seed_rows for e in eps if e['censored'])
    nep=sum(len(eps) for _,eps,_,_,_,_,_ in seed_rows)
    first_durs=np.array([eps[0]['dur'] for _,eps,_,_,_,_,_ in seed_rows if eps and not eps[0]['censored']],float)
    def q(a):
        return "na" if len(a)==0 else f"n={len(a)} med={np.median(a):.1f} p10={np.percentile(a,10):.1f} p90={np.percentile(a,90):.1f} min={a.min():.0f} max={a.max():.0f} mean={a.mean():.1f}"
    print(f"ARM arm={arm} seeds_diverged={len(div)}/30 episodes_pooled={nep} censored_episodes={cens} "
          f"dur_td[{q(durs)}] first_ep_dur_td[{q(first_durs)}] "
          f"share_dur_le10={np.mean(durs<=10) if len(durs) else float('nan'):.4f} le30={np.mean(durs<=30) if len(durs) else float('nan'):.4f} "
          f"le60={np.mean(durs<=60) if len(durs) else float('nan'):.4f} le120={np.mean(durs<=120) if len(durs) else float('nan'):.4f} "
          f"le250={np.mean(durs<=250) if len(durs) else float('nan'):.4f} "
          f"med_ratio={np.median([r[6]/r[5] for r in seed_rows]):.4f} med_diff={res[(arm,0.005)][0]['med']-res[('baseline',0.005)][0]['med']:+.4f}")
# pooled (episodes non-independent: same seed across arms, persistent arms recur)
for label,sel in [("all9arms",all_eps),
                  ("oneoff_force_stop",[e for e in all_eps if e['arm'].startswith(('force','stop'))]),
                  ("persistent_filter_sealed",[e for e in all_eps if e['arm'] in ('earn_filter','pretend_sealed','skip_sealed')])]:
    d=np.array([e['dur'] for e in sel if not e['censored']],float)
    c=np.array([e['cal'] for e in sel if not e['censored']],float)
    print(f"POOLED {label} episodes={len(sel)} censored={sum(e['censored'] for e in sel)} "
          f"dur_td n={len(d)} med={np.median(d):.1f} p10={np.percentile(d,10):.1f} p25={np.percentile(d,25):.1f} p75={np.percentile(d,75):.1f} "
          f"p90={np.percentile(d,90):.1f} min={d.min():.0f} max={d.max():.0f} mean={d.mean():.1f} "
          f"cal_days med={np.median(c):.0f} p90={np.percentile(c,90):.0f} max={c.max():.0f} "
          f"le10={np.mean(d<=10):.4f} le30={np.mean(d<=30):.4f} le60={np.mean(d<=60):.4f} le120={np.mean(d<=120):.4f} le250={np.mean(d<=250):.4f} gt250={np.mean(d>250):.4f}")
    hist=[(0,10),(11,30),(31,60),(61,120),(121,250),(251,10**9)]
    print(f"HIST {label} "+" ".join(f"{a}-{b if b<10**9 else 'inf'}:{int(((d>=a)&(d<=b)).sum())}" for a,b in hist))
print("TRIALS arms=9 perturbations x30 seeds, costs 3 (paths identical), new_param_search=0, episodes pooled non-independent")
print("NOTE resync requires identical (sym,ent,ex); same-day same-stock re-entry with different exit counts unmatched; "
      "duration from first unmatched entry, not perturbation trigger day (force/stop trigger precedes first unmatched entry by construction in most cases); "
      "earn_filter/pretend/skip are persistent rule changes so resync is temporary and re-divergence follows; force/stop are state-contingent one-off exits but can recur on later trades.")

# ================= 1882 tail: gate idle-gap timing vs resync (descriptive only) =================
print("DEF1882 gap between consecutive trades in segment [prev matched anchor]+unmatched+[resync anchor], len=next.ent-prev.ex, idle if len>0; "
      "position leading/internal/terminal/spanning(no unmatched that side); appearance=start=prev.ex, end=next.ent; timing start-first, resync-start, (start-first)/dur; "
      "idle-day gate decomposition t in [start,end): gate_off=not above[t-1], gate_on_no_cand=above[t-1] & arm cand[t] None, cand_present_no_entry otherwise (sealed/pend/skip not subdivided); "
      "censored counted only; bins fixed descriptive; no threshold scan, no pass claim.")
assert len(all_eps) == 1079 and sum(e['censored'] for e in all_eps) == 38
_d = np.array([e['dur'] for e in all_eps if not e['censored']], float)
assert len(_d) == 1041 and abs(np.median(_d) - 29.0) < 1e-9
print(f"ANCHOR1882 episodes={len(all_eps)} censored={sum(e['censored'] for e in all_eps)} dur_n={len(_d)} dur_med={np.median(_d):.1f} (1872/1877: 1079/38/1041/29.0)")

def cand_list(arm, side):
    return cands_f if (side == 'pert' and arm == 'earn_filter') else cands

def gate_class(arm, side, t):
    if not above[t-1]: return 'gate_off'
    if cand_list(arm, side)[t] is None: return 'gate_on_no_cand'
    return 'cand_present_no_entry'

gap_rows = []   # one per gap (uncensored episodes only)
ep_rows = []    # one per uncensored episode
for ei, e in enumerate(all_eps):
    if e['censored']: continue
    assert e['sync_b']['ent'] == e['sync_p']['ent'] == e['resync_ent']
    assert e['sync_b']['sym'] == e['sync_p']['sym'] and e['sync_b']['ex'] == e['sync_p']['ex']
    sides = {}
    for side, unmatched, prev, sync in [('base', e['ub'], e['prev_b'], e['sync_b']),
                                        ('pert', e['up'], e['prev_p'], e['sync_p'])]:
        seq = ([prev] if prev else []) + unmatched + [sync]
        gaps = []
        for a, b in zip(seq[:-1], seq[1:]):
            if prev is not None and a is prev and b is sync: pos = 'spanning'
            elif prev is not None and a is prev: pos = 'leading'
            elif b is sync: pos = 'terminal'
            else: pos = 'internal'
            if prev is None and a is unmatched[0] and b is sync: pos = 'terminal'
            elif prev is None and b is not sync: pos = 'internal'
            ln = int(b['ent'] - a['ex']); assert ln >= 0, (e['arm'], e['seed'], side, a, b)
            g = dict(ep=ei, arm=e['arm'], seed=e['seed'], side=side, pos=pos, start=int(a['ex']), end=int(b['ent']),
                     length=ln, idle=ln > 0, start_rel_first=int(a['ex'] - e['first']),
                     wait_start_to_sync=int(e['resync_ent'] - a['ex']), end_to_sync=int(e['resync_ent'] - b['ent']),
                     frac_start=(a['ex'] - e['first']) / e['dur'], frac_end=(b['ent'] - e['first']) / e['dur'],
                     dur=e['dur'], first=e['first'], resync=e['resync_ent'],
                     gate_off=0, gate_on_no_cand=0, cand_present_no_entry=0,
                     clip_idle=int(max(0, min(b['ent'], e['resync_ent']) - max(a['ex'], e['first']))))
            for t in range(a['ex'], b['ent']):
                g[gate_class(e['arm'], side, t)] += 1
            assert g['gate_off'] + g['gate_on_no_cand'] + g['cand_present_no_entry'] == ln
            gaps.append(g); gap_rows.append(g)
        sides[side] = gaps
    tb = [g for g in sides['base'] if g['pos'] in ('terminal', 'spanning')]
    tp = [g for g in sides['pert'] if g['pos'] in ('terminal', 'spanning')]
    assert len(tb) == 1 and len(tp) == 1
    tb, tp = tb[0], tp[0]
    # accounting identity: same resync ent => terminal length diff = -(terminal start diff)
    assert tp['length'] - tb['length'] == -(tp['start'] - tb['start'])
    overlap = max(0, min(tb['end'], tp['end']) - max(tb['start'], tp['start']))
    idle_all = [g for s in ('base', 'pert') for g in sides[s] if g['idle']]
    idle_b = [g for g in sides['base'] if g['idle']]; idle_p = [g for g in sides['pert'] if g['idle']]
    first_idle = min(idle_all, key=lambda g: (g['start'], g['side'])) if idle_all else None
    last_idle = max(idle_all, key=lambda g: (g['start'], g['side'])) if idle_all else None
    nan = float('nan')
    ep_rows.append(dict(ep=ei, arm=e['arm'], seed=e['seed'], dur=e['dur'],
        any_idle_base=bool(idle_b), any_idle_pert=bool(idle_p),
        n_idle_base=len(idle_b), n_idle_pert=len(idle_p), n_idle=len(idle_all),
        clip_idle_base=sum(g['clip_idle'] for g in sides['base']),
        clip_idle_pert=sum(g['clip_idle'] for g in sides['pert']),
        term_len_base=tb['length'], term_len_pert=tp['length'],
        term_start_diff=tp['start'] - tb['start'], term_overlap=overlap,
        term_cat=('both' if tb['idle'] and tp['idle'] else 'only_base' if tb['idle']
                  else 'only_pert' if tp['idle'] else 'neither'),
        first_idle_wait=first_idle['wait_start_to_sync'] if first_idle else nan,
        first_idle_frac=first_idle['frac_start'] if first_idle else nan,
        first_idle_pos=first_idle['pos'] if first_idle else 'none',
        first_idle_side=first_idle['side'] if first_idle else 'none',
        last_idle_wait=last_idle['wait_start_to_sync'] if last_idle else nan,
        last_idle_frac=last_idle['frac_start'] if last_idle else nan,
        last_idle_pos=last_idle['pos'] if last_idle else 'none',
        max_gap_len=max([g['length'] for g in idle_all], default=0)))
assert len(ep_rows) == 1041
print(f"CHECKS gaps={len(gap_rows)} idle_gaps={sum(g['idle'] for g in gap_rows)} ep_rows={len(ep_rows)} "
      f"term_cat_sum={sum(1 for r in ep_rows)} identity_terminal_len_diff=OK gate_decomp_sum=OK sync_anchor_same=OK")

STRATA = [('all9', lambda a: True),
          ('oneoff_force_stop', lambda a: a.startswith(('force', 'stop'))),
          ('persistent', lambda a: a in ('earn_filter', 'pretend_sealed', 'skip_sealed')),
          ('force3', lambda a: a.startswith('force')),
          ('stop2', lambda a: a.startswith('stop')),
          ('earn_filter', lambda a: a == 'earn_filter'),
          ('pretend_skip', lambda a: a in ('pretend_sealed', 'skip_sealed'))]
STRATA += [(a, (lambda a0: lambda a: a == a0)(a)) for a in ARMS[1:]]
LEN_BINS = [(0,0,'0'),(1,1,'1'),(2,5,'2-5'),(6,10,'6-10'),(11,20,'11-20'),(21,10**9,'>20')]
WAIT_BINS = [(1,10,'1-10'),(11,30,'11-30'),(31,60,'31-60'),(61,120,'61-120'),(121,10**9,'>120')]
def qs(a):
    a = np.array(a, float); a = a[np.isfinite(a)]
    if len(a) == 0: return "n=0"
    return (f"n={len(a)} med={np.median(a):.1f} p25={np.percentile(a,25):.1f} p75={np.percentile(a,75):.1f} "
            f"p90={np.percentile(a,90):.1f} min={a.min():.0f} max={a.max():.0f} mean={a.mean():.1f}")
def qsf(a):
    a = np.array(a, float); a = a[np.isfinite(a)]
    if len(a) == 0: return "n=0"
    return f"n={len(a)} med={np.median(a):+.3f} p25={np.percentile(a,25):+.3f} p75={np.percentile(a,75):+.3f} min={a.min():+.3f} max={a.max():+.3f}"

for label, sel in STRATA:
    gs = [g for g in gap_rows if sel(g['arm'])]
    eps = [r for r in ep_rows if sel(r['arm'])]
    print(f"STRATUM1882 {label} episodes={len(eps)} gaps={len(gs)} idle_gaps={sum(g['idle'] for g in gs)}")
    for side in ('base', 'pert'):
        for pos in ('leading', 'internal', 'terminal', 'spanning', 'ALL'):
            gg = [g for g in gs if g['side'] == side and (pos == 'ALL' or g['pos'] == pos)]
            if not gg: continue
            idle = [g for g in gg if g['idle']]
            print(f"GAPDIST {label} side={side} pos={pos} gaps={len(gg)} idle={len(idle)} idle_share={len(idle)/len(gg):.4f} "
                  f"len[{qs([g['length'] for g in gg])}] idle_len[{qs([g['length'] for g in idle])}] "
                  + "lenbins " + " ".join(f"{lab}:{sum(lo<=g['length']<=hi for g in gg)}" for lo,hi,lab in LEN_BINS))
            if idle:
                print(f"GAPTIME {label} side={side} pos={pos} idle={len(idle)} start_rel_first[{qs([g['start_rel_first'] for g in idle])}] "
                      f"wait_start_to_sync[{qs([g['wait_start_to_sync'] for g in idle])}] end_to_sync[{qs([g['end_to_sync'] for g in idle])}] "
                      f"frac_start[{qsf([g['frac_start'] for g in idle])}] "
                      + "waitbins " + " ".join(f"{lab}:{sum(lo<=g['wait_start_to_sync']<=hi for g in idle)}" for lo,hi,lab in WAIT_BINS))
            tot = sum(g['length'] for g in idle)
            if tot:
                print(f"GATEDECOMP {label} side={side} pos={pos} idle_days={tot} "
                      + " ".join(f"{c}={sum(g[c] for g in idle)}({sum(g[c] for g in idle)/tot:.4f})"
                                 for c in ('gate_off','gate_on_no_cand','cand_present_no_entry')))
    n = len(eps)
    if n:
        both = sum(r['any_idle_base'] and r['any_idle_pert'] for r in eps)
        either = sum(r['any_idle_base'] or r['any_idle_pert'] for r in eps)
        print(f"EPGAP {label} episodes={n} any_idle_base={sum(r['any_idle_base'] for r in eps)}({np.mean([r['any_idle_base'] for r in eps]):.4f}) "
              f"any_idle_pert={sum(r['any_idle_pert'] for r in eps)}({np.mean([r['any_idle_pert'] for r in eps]):.4f}) both={both}({both/n:.4f}) "
              f"either={either}({either/n:.4f}) neither={n-either}({(n-either)/n:.4f}) "
              f"n_idle[{qs([r['n_idle'] for r in eps])}] clip_idle_base[{qs([r['clip_idle_base'] for r in eps])}] "
              f"clip_idle_pert[{qs([r['clip_idle_pert'] for r in eps])}] clip_idle_diff_pert-base[{qs([r['clip_idle_pert']-r['clip_idle_base'] for r in eps])}] "
              f"max_gap_len[{qs([r['max_gap_len'] for r in eps])}]")
        fi = [r for r in eps if np.isfinite(r['first_idle_frac'])]
        if fi:
            fb = [('<=0', lambda x: x <= 0), ('(0,.25]', lambda x: 0 < x <= .25), ('(.25,.5]', lambda x: .25 < x <= .5),
                  ('(.5,.75]', lambda x: .5 < x <= .75), ('(.75,1)', lambda x: .75 < x < 1)]
            print(f"FIRSTIDLE {label} n={len(fi)} frac_start[{qsf([r['first_idle_frac'] for r in fi])}] "
                  f"wait_to_sync[{qs([r['first_idle_wait'] for r in fi])}] "
                  + "fracbins " + " ".join(f"{lab}:{sum(f(r['first_idle_frac']) for r in fi)}" for lab, f in fb)
                  + " pos " + " ".join(f"{p}:{sum(r['first_idle_pos']==p for r in fi)}" for p in ('leading','internal','terminal','spanning'))
                  + " side " + " ".join(f"{s}:{sum(r['first_idle_side']==s for r in fi)}" for s in ('base','pert')))
            print(f"LASTIDLE {label} n={len(fi)} frac_start[{qsf([r['last_idle_frac'] for r in fi])}] "
                  f"wait_to_sync[{qs([r['last_idle_wait'] for r in fi])}] "
                  + "fracbins " + " ".join(f"{lab}:{sum(f(r['last_idle_frac']) for r in fi)}" for lab, f in fb)
                  + " pos " + " ".join(f"{p}:{sum(r['last_idle_pos']==p for r in fi)}" for p in ('leading','internal','terminal','spanning')))
        cats = {c: sum(r['term_cat'] == c for r in eps) for c in ('both','only_base','only_pert','neither')}
        print(f"TERMINAL {label} episodes={n} " + " ".join(f"{c}={v}({v/n:.4f})" for c, v in cats.items())
              + f" term_len_base[{qs([r['term_len_base'] for r in eps])}] term_len_pert[{qs([r['term_len_pert'] for r in eps])}] "
              f"term_len_max[{qs([max(r['term_len_base'],r['term_len_pert']) for r in eps])}] "
              f"term_overlap[{qs([r['term_overlap'] for r in eps])}] overlap_gt0={np.mean([r['term_overlap']>0 for r in eps]):.4f} "
              f"term_start_diff_pert-base[{qs([r['term_start_diff'] for r in eps])}] "
              f"pert_waits_longer={np.mean([r['term_len_pert']>r['term_len_base'] for r in eps]):.4f} "
              f"base_waits_longer={np.mean([r['term_len_base']>r['term_len_pert'] for r in eps]):.4f} "
              f"equal={np.mean([r['term_len_base']==r['term_len_pert'] for r in eps]):.4f}")
        for v in ('term_len_base','term_len_pert','n_idle','clip_idle_base','clip_idle_pert','max_gap_len',
                  'first_idle_wait','last_idle_wait','first_idle_frac','last_idle_frac'):
            pairs = [(r[v], r['dur']) for r in eps if np.isfinite(r[v])]
            x = np.array([p[0] for p in pairs], float); y = np.array([p[1] for p in pairs], float)
            if len(x) >= 10 and len(np.unique(x)) >= 2:
                print(f"CORR1882 {label} var={v} n={len(x)} rho_vs_dur={stats.spearmanr(x,y).statistic:+.3f}")
            else:
                print(f"CORR1882 {label} var={v} n={len(x)} rho_vs_dur=na")
print("TRIALS1882 episodes=1079 (1041 uncensored) from 9 existing perturbation arms x30 seeds, new_param_search=0, bins fixed descriptive, "
      "episodes non-independent (same seed across arms, persistent arms recur, force episodes repeat across seeds)")
print("NOTE1882 terminal gap ends at resync by construction (end_to_sync=0) and terminal length diff is accounting identity vs last-exit phase diff; "
      "leading gap may start before episode first (frac_start<0); spanning side had no unmatched trade so its single gap covers anchor->resync; "
      "cand_present_no_entry mixes sealed-first pend wait, skip_sealed no-buy and pend-substitute timing, not subdivided (unverified split); "
      "gate decomposition uses arm candidate list (earn_filter filtered list on pert side), gate itself common above[t-1].")

# ================= 1887 tail: persistent-arm no-terminal-gap sync composition (descriptive only) =================
print("DEF1887 subset = uncensored episodes with term_cat=neither (both terminal gaps=0, 1882 definition); "
      "calendar-round overlap = unmatched entry-date sequence identical in order (seq_ent) [also seq_ex, set overlaps, positional shares]; "
      "same-ticket overlap = unmatched sym sequence identical in order (seq_sym); 2x2 seq_ent x seq_sym is main composition; "
      "sync anchor itself same sym+ent+ex by construction (100%, not counted as overlap); last/first unmatched pair and any-pair overlaps reported separately; "
      "no new params, no threshold scan, no split-half change, no pass claim.")
_neither_idx = [r['ep'] for r in ep_rows if r['term_cat'] == 'neither']
assert len(_neither_idx) == 281, len(_neither_idx)
from collections import Counter as _Counter
_arm_cnt = _Counter(all_eps[i]['arm'] for i in _neither_idx)
assert _arm_cnt.get('earn_filter',0) == 272 and _arm_cnt.get('skip_sealed',0) == 9 and sum(_arm_cnt.values()) == 281, _arm_cnt
print(f"ANCHOR1887 neither={len(_neither_idx)} share_all1041={len(_neither_idx)/1041:.4f} by_arm={dict(_arm_cnt)} (1882: 281/1041=0.2699, earn272+skip9, persistent 281/694=0.4049)")

rows1887 = []
for ei in _neither_idx:
    e = all_eps[ei]; ub, up = e['ub'], e['up']
    # terminal gap 0 both sides: last unmatched (or prev anchor if none) ex == resync ent
    lb = ub[-1] if ub else e['prev_b']; lp = up[-1] if up else e['prev_p']
    assert lb is not None and lp is not None
    assert lb['ex'] == e['resync_ent'] and lp['ex'] == e['resync_ent'], (e['arm'], e['seed'])
    assert e['sync_b']['sym'] == e['sync_p']['sym'] and e['sync_b']['ent'] == e['sync_p']['ent'] == e['resync_ent']
    ent_b = [t['ent'] for t in ub]; ent_p = [t['ent'] for t in up]
    ex_b = [t['ex'] for t in ub]; ex_p = [t['ex'] for t in up]
    sym_b = [t['sym'] for t in ub]; sym_p = [t['sym'] for t in up]
    seq_ent = ent_b == ent_p; seq_ex = ex_b == ex_p; seq_sym = sym_b == sym_p
    # if seq_ent and seq_sym both, pairs would be (sym,ent) identical; ex must differ somewhere or they'd be matched anchors
    cat = ('both_seq' if seq_ent and seq_sym else 'cal_only' if seq_ent else 'ticket_only' if seq_sym else 'neither_seq')
    nmin = min(len(ub), len(up))
    pos_ent = (sum(ent_b[i] == ent_p[i] for i in range(nmin)) / nmin) if nmin else float('nan')
    pos_sym = (sum(sym_b[i] == sym_p[i] for i in range(nmin)) / nmin) if nmin else float('nan')
    pos_both = (sum(ent_b[i] == ent_p[i] and sym_b[i] == sym_p[i] for i in range(nmin)) / nmin) if nmin else float('nan')
    def jac(a, b):
        A, B = set(a), set(b)
        return len(A & B) / len(A | B) if (A | B) else float('nan')
    er = next(r for r in ep_rows if r['ep'] == ei)
    pool_b = cands[e['resync_ent']]; pool_p = (cands_f if e['arm'] == 'earn_filter' else cands)[e['resync_ent']]
    rows1887.append(dict(ep=ei, arm=e['arm'], seed=e['seed'], dur=e['dur'], nb=len(ub), np_=len(up),
        ndiff=len(up)-len(ub), seq_ent=seq_ent, seq_ex=seq_ex, seq_sym=seq_sym, cat=cat,
        pos_ent=pos_ent, pos_sym=pos_sym, pos_both=pos_both,
        jac_ent=jac(ent_b, ent_p), jac_ex=jac(ex_b, ex_p), jac_sym=jac(sym_b, sym_p),
        ent_set_eq=set(ent_b)==set(ent_p), sym_set_eq=set(sym_b)==set(sym_p),
        any_same_ent=bool(set(ent_b)&set(ent_p)), any_same_sym=bool(set(sym_b)&set(sym_p)),
        any_same_sym_ent=bool(set(zip(sym_b,ent_b))&set(zip(sym_p,ent_p))),
        any_same_ent_ex=bool(set(zip(ent_b,ex_b))&set(zip(ent_p,ex_p))),
        last_both_unmatched=bool(ub and up),
        last_ent_same=bool(ub and up and ub[-1]['ent']==up[-1]['ent']),
        last_sym_same=bool(ub and up and ub[-1]['sym']==up[-1]['sym']),
        last_ent_diff=(up[-1]['ent']-ub[-1]['ent']) if (ub and up) else 0,
        last_hold_b=(ub[-1]['ex']-ub[-1]['ent']) if ub else -1,
        last_hold_p=(up[-1]['ex']-up[-1]['ent']) if up else -1,
        first_ent_same=bool(ub and up and ub[0]['ent']==up[0]['ent']),
        first_sym_same=bool(ub and up and ub[0]['sym']==up[0]['sym']),
        first_ent_diff=(up[0]['ent']-ub[0]['ent']) if (ub and up) else 0,
        any_idle=bool(er['any_idle_base'] or er['any_idle_pert']), n_idle=er['n_idle'],
        pool_base=(len(pool_b) if pool_b is not None else 0),
        pool_pert=(len(pool_p) if pool_p is not None else 0),
        sync_sym_in_unmatched_b=e['sync_b']['sym'] in sym_b,
        sync_sym_in_unmatched_p=e['sync_p']['sym'] in sym_p))
assert len(rows1887) == 281
print(f"CHECKS1887 rows={len(rows1887)} terminal_ex_eq_resync_both=OK sync_anchor_same=OK cat_sum={sum(1 for r in rows1887)}")

def _share(rows, key):
    return f"{sum(bool(r[key]) for r in rows)}({np.mean([bool(r[key]) for r in rows]):.4f})" if rows else "na"
for label, sel in [('all_neither', lambda a: True), ('earn_filter', lambda a: a=='earn_filter'),
                   ('skip_sealed', lambda a: a=='skip_sealed')]:
    rows = [r for r in rows1887 if sel(r['arm'])]
    n = len(rows)
    if not n: continue
    cats = {c: sum(r['cat']==c for r in rows) for c in ('both_seq','cal_only','ticket_only','neither_seq')}
    print(f"COMP1887 {label} n={n} " + " ".join(f"{c}={v}({v/n:.4f})" for c,v in cats.items())
          + f" seq_ent={_share(rows,'seq_ent')} seq_ex={_share(rows,'seq_ex')} seq_sym={_share(rows,'seq_sym')}"
          + f" ent_set_eq={_share(rows,'ent_set_eq')} sym_set_eq={_share(rows,'sym_set_eq')}"
          + f" nb_eq_np={sum(r['nb']==r['np_'] for r in rows)}({np.mean([r['nb']==r['np_'] for r in rows]):.4f})")
    print(f"ROUNDS1887 {label} dur[{qs([r['dur'] for r in rows])}] nb[{qs([r['nb'] for r in rows])}] np[{qs([r['np_'] for r in rows])}] "
          f"ndiff_pert-base[{qs([r['ndiff'] for r in rows])}] pos_ent_share[{qsf([r['pos_ent'] for r in rows])}] "
          f"pos_sym_share[{qsf([r['pos_sym'] for r in rows])}] pos_both_share[{qsf([r['pos_both'] for r in rows])}] "
          f"jac_ent[{qsf([r['jac_ent'] for r in rows])}] jac_ex[{qsf([r['jac_ex'] for r in rows])}] jac_sym[{qsf([r['jac_sym'] for r in rows])}]")
    print(f"PAIR1887 {label} any_same_ent={_share(rows,'any_same_ent')} any_same_sym={_share(rows,'any_same_sym')} "
          f"any_same_sym_ent={_share(rows,'any_same_sym_ent')} any_same_ent_ex={_share(rows,'any_same_ent_ex')} "
          f"last_both_unmatched={_share(rows,'last_both_unmatched')} last_ent_same={_share(rows,'last_ent_same')} "
          f"last_sym_same={_share(rows,'last_sym_same')} last_ent_diff[{qs([r['last_ent_diff'] for r in rows])}] "
          f"last_hold_base[{qs([r['last_hold_b'] for r in rows])}] last_hold_pert[{qs([r['last_hold_p'] for r in rows])}] "
          f"first_ent_same={_share(rows,'first_ent_same')} first_sym_same={_share(rows,'first_sym_same')} "
          f"first_ent_diff[{qs([r['first_ent_diff'] for r in rows])}]")
    print(f"CTX1887 {label} any_idle_earlier={_share(rows,'any_idle')} n_idle[{qs([r['n_idle'] for r in rows])}] "
          f"pool_base_at_resync[{qs([r['pool_base'] for r in rows])}] pool_pert_at_resync[{qs([r['pool_pert'] for r in rows])}] "
          f"sync_sym_in_unmatched_base={_share(rows,'sync_sym_in_unmatched_b')} sync_sym_in_unmatched_pert={_share(rows,'sync_sym_in_unmatched_p')} "
          f"seeds={len(set(r['seed'] for r in rows))}")
    # composition by fixed descriptive duration bins
    for lo,hi,lab in [(0,10,'<=10'),(11,30,'11-30'),(31,60,'31-60'),(61,10**9,'>60')]:
        rr = [r for r in rows if lo <= r['dur'] <= hi]
        if rr:
            print(f"DURBIN1887 {label} dur={lab} n={len(rr)}({len(rr)/n:.4f}) "
                  + " ".join(f"{c}={sum(r['cat']==c for r in rr)}({np.mean([r['cat']==c for r in rr]):.4f})"
                             for c in ('both_seq','cal_only','ticket_only','neither_seq'))
                  + f" last_ent_same={_share(rr,'last_ent_same')} last_sym_same={_share(rr,'last_sym_same')}")
    for c in ('both_seq','cal_only','ticket_only','neither_seq'):
        rr = [r for r in rows if r['cat']==c]
        if rr:
            print(f"CAT1887 {label} cat={c} n={len(rr)} dur[{qs([r['dur'] for r in rr])}] nb[{qs([r['nb'] for r in rr])}] "
                  f"np[{qs([r['np_'] for r in rr])}] any_idle={_share(rr,'any_idle')} pool_base[{qs([r['pool_base'] for r in rr])}]")
print("TRIALS1887 subset=281 neither-terminal-gap episodes of 1041 uncensored (9 existing arms x30 seeds), new_param_search=0, episodes non-independent")
print("NOTE1887 sync anchor same sym+ent+ex by construction, excluded from overlap counts; seq identity requires equal round counts and order; "
      "both_seq pairs share sym+ent but differ in ex somewhere (else matched anchor, episode would split); "
      "pool sizes at resync are candidate-list lengths that day (earn pert=filtered list), descriptive only, shuffle-rank coincidence probability not computed (unverified).")

# ================= 1892 tail: anchor-round same-ticket mechanical probability (descriptive only) =================
print("DEF1892 subset=281 neither-terminal-gap sync episodes (1887); anchor round = resync entry day t; "
      "pool_base=cands[t], pool_pert=cands_f[t] earn_filter else cands[t]; entry route verified by instrumented rerun "
      "(baseline/earn_filter/skip_sealed trades identical to engine); p_ind=|A cap B|/(|A|*|B|) independent uniform first picks; "
      "p_common = Monte Carlo over fresh seeds s of actual mechanism rng=default_rng(s) shuffle(A) vs default_rng(s) shuffle(B) "
      "(same seed both sides, as engine rng(k,t)), arm sealed rules applied (baseline/earn: sealed first -> pend first non-sealed rest; "
      "skip_sealed: sealed first -> no ticket); p_same_ticket=both produce ticket (fresh or pend) and equal; "
      "p_sync_round=routes equal (fresh/fresh or pend/pend) and ticket equal (pend fill/exit deferral assumed identical for same ticket, unverified); "
      "waiting rounds = geometric mixture over episodes p_i (each aligned round redraws same p_i, independent rounds assumed): "
      "survival(m)=mean((1-p_i)^m), mean wait=mean(1/p_i); aligned round = both sides free and draw same day (calendar aligned, ~10td apart, gate gaps excluded); "
      "281 conditioned on sync success at anchor (selection), pool dist is success-conditioned; no new params, no threshold scan, no split-half, no pass claim.")
def _run_meta(k, arm):
    cand = cands_f if arm == "earn_filter" else cands
    hold=-1; exd=0; pend=-1; pend_meta=None; trades=[]; cur=None
    for t in range(s0, e0+1):
        sellable = (traded[t,hold] and not dnS[t,hold]) if hold>=0 else False
        if hold>=0 and t>=exd and (sellable or t==e0):
            cur.update(ex=t); trades.append(cur); hold=-1; cur=None
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; exd=t+10
                cur=dict(sym=syms[hold],ent=t,route='pend',draw_t=pend_meta['draw_t'],pool=pend_meta['pool']); pend=-1; pend_meta=None
            if cand[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cand[t]]; pool=cl.copy()
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    if arm!="skip_sealed":
                        rest=[x for x in cl[1:] if not luS[t,x]]
                        if rest: pend=rest[0]; pend_meta=dict(draw_t=t,pool=pool)
                else:
                    hold=i; exd=t+10; cur=dict(sym=syms[hold],ent=t,route='fresh',draw_t=t,pool=pool)
    return trades
_meta={}
for _arm in ["baseline","earn_filter","skip_sealed"]:
    for _k in range(30):
        _tr=_run_meta(_k,_arm); _orig=res[(_arm,0.005)][2][_k]
        assert [(x['sym'],x['ent'],x['ex']) for x in _tr]==[(x['sym'],x['ent'],x['ex']) for x in _orig],(_arm,_k)
        _meta[(_arm,_k)]={(x['sym'],x['ent'],x['ex']):x for x in _tr}
print("CHECKS1892 instrumented_rerun_trades_match_engine=OK arms=baseline,earn_filter,skip_sealed seeds=30")
rows1892=[]
for ei in _neither_idx:
    e=all_eps[ei]; k=e['seed']; t=e['resync_ent']
    mb=_meta[("baseline",k)][(e['sync_b']['sym'],e['sync_b']['ent'],e['sync_b']['ex'])]
    mp=_meta[(e['arm'],k)][(e['sync_p']['sym'],e['sync_p']['ent'],e['sync_p']['ex'])]
    A=[int(x) for x in cands[t]]; B=[int(x) for x in (cands_f if e['arm']=='earn_filter' else cands)[t]]
    assert mb['pool']==A and mp['pool']==B
    inter=len(set(A)&set(B))
    assert set(B)<=set(A)  # earn subset / skip equal
    ent_b={x['ent'] for x in e['ub']}; ent_p={x['ent'] for x in e['up']}
    rows1892.append(dict(arm=e['arm'],seed=k,t=t,A=A,B=B,nb=len(A),np_=len(B),inter=inter,
        identical=(A==B),route_b=mb['route'],route_p=mp['route'],draw_b=mb['draw_t'],draw_p=mp['draw_t'],
        sealed_b=int(sum(bool(luS[t,x]) for x in A)),sealed_p=int(sum(bool(luS[t,x]) for x in B)),
        p_ind=inter/(len(A)*len(B)),aligned_fail=len(ent_b&ent_p),dur=e['dur']))
assert len(rows1892)==281
print(f"ROUTE1892 fresh_fresh={sum(r['route_b']=='fresh' and r['route_p']=='fresh' for r in rows1892)}/281 "
      f"same_draw_day_anchor={sum(r['draw_b']==r['t'] and r['draw_p']==r['t'] for r in rows1892)}/281 "
      f"identical_pools={sum(r['identical'] for r in rows1892)}/281 earn_identical={sum(r['identical'] and r['arm']=='earn_filter' for r in rows1892)}/272 "
      f"skip_identical={sum(r['identical'] and r['arm']=='skip_sealed' for r in rows1892)}/9")
from collections import Counter as _C
print("POOLPAIR1892 "+" ".join(f"{a}:{nb}/{np_}={v}" for (a,nb,np_),v in sorted(_C((r['arm'],r['nb'],r['np_']) for r in rows1892).items())))
print("POOLNB1892 "+" ".join(f"{n}={v}" for n,v in sorted(_C(r['nb'] for r in rows1892).items())))
print("POOLNP1892 "+" ".join(f"{n}={v}" for n,v in sorted(_C(r['np_'] for r in rows1892).items())))
# Monte Carlo common-seed mechanism, grouped by exact config
S_MC=10000
def _outcome(arm_side, cl, t):
    i=cl[0]
    if not luS[t,i]: return ('fresh',i)
    if arm_side=='skip_sealed': return (None,None)
    rest=[x for x in cl[1:] if not luS[t,x]]
    return ('pend',rest[0]) if rest else (None,None)
_cfg={}
for r in rows1892:
    key=(r['arm'],tuple(r['A']),tuple(r['B']),tuple(bool(luS[r['t'],x]) for x in r['A']))
    r['cfg']=key; _cfg.setdefault(key,[]).append(r)
for ci,(key,rs) in enumerate(sorted(_cfg.items(),key=lambda kv:(kv[0][0],kv[0][1],kv[0][2]))):
    arm,A,B,_sealed=key; t=rs[0]['t']
    same_t=same_e=both=0
    for s in range(S_MC):
        seed=900000000+ci*100000+s
        a=list(A); np.random.default_rng(seed).shuffle(a); ob=_outcome('baseline',a,t)
        b=list(B); np.random.default_rng(seed).shuffle(b); op=_outcome(arm,b,t)
        both+= ob[1] is not None and op[1] is not None
        same_t+= ob[1] is not None and ob[1]==op[1]
        same_e+= ob[0] is not None and ob==op
    for r in rs:
        r['p_common_ticket']=same_t/S_MC; r['p_sync']=same_e/S_MC; r['p_both_ticket']=both/S_MC
print(f"MC1892 configs={len(_cfg)} seeds_per_config={S_MC} fresh_seed_base=900000000")
def _q(a):
    a=np.array(a,float); return f"n={len(a)} med={np.median(a):.4f} p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f} min={a.min():.4f} max={a.max():.4f} mean={a.mean():.4f}"
def _wait(ps):
    ps=np.array(ps,float)
    surv=lambda m: float(np.mean((1-ps)**m))
    med=next(m for m in range(1,10000) if surv(m)<=0.5)
    p90=next(m for m in range(1,10000) if surv(m)<=0.1)
    return (f"mean_wait_rounds={np.mean(1/ps):.3f} med_wait={med} p90_wait={p90} "
            + " ".join(f"P_le{m}={1-surv(m):.4f}" for m in (1,2,3,5,10))
            + f" fixed_meanp_mean_wait={1/ps.mean():.3f}")
for label,sel in [('all281',lambda r:True),('earn_filter',lambda r:r['arm']=='earn_filter'),
                  ('skip_sealed',lambda r:r['arm']=='skip_sealed'),
                  ('identical_pools',lambda r:r['identical']),
                  ('nonidentical_earn',lambda r:not r['identical'])]:
    rs=[r for r in rows1892 if sel(r)]
    if not rs: continue
    # MC se of mean p_sync: configs independent seed blocks, rows sharing config share estimate
    var=0.0
    for key in set(r['cfg'] for r in rs):
        w=sum(1 for r in rs if r['cfg']==key); p=next(r['p_sync'] for r in rs if r['cfg']==key)
        var+=(w/len(rs))**2 * p*(1-p)/S_MC
    print(f"PROB1892 {label} n={len(rs)} nb[{_q([r['nb'] for r in rs])}] np[{_q([r['np_'] for r in rs])}] "
          f"sealed_b_mean={np.mean([r['sealed_b'] for r in rs]):.4f} sealed_p_mean={np.mean([r['sealed_p'] for r in rs]):.4f} "
          f"p_ind[{_q([r['p_ind'] for r in rs])}] p_common_ticket[{_q([r['p_common_ticket'] for r in rs])}] "
          f"p_sync_round[{_q([r['p_sync'] for r in rs])}] p_sync_mean_mc_se={np.sqrt(var):.4f} "
          f"sum_p_ind={sum(r['p_ind'] for r in rs):.2f} sum_p_sync={sum(r['p_sync'] for r in rs):.2f}")
    print(f"WAIT1892 {label} model=independent_uniform {_wait([r['p_ind'] for r in rs])}")
    print(f"WAIT1892 {label} model=common_seed_sync {_wait([r['p_sync'] for r in rs])}")
    print(f"EMPIR1892 {label} aligned_fail_rounds_in_episode[{_q([r['aligned_fail'] for r in rs])}] "
          f"rounds_to_sync_incl_anchor[{_q([r['aligned_fail']+1 for r in rs])}] dur_td_med={np.median([r['dur'] for r in rs]):.1f}")
print("TRIALS1892 subset=281 success-conditioned sync anchors, MC configs x10000 fresh seeds (probability estimation, not parameter search), new_param_search=0, episodes non-independent")
print("NOTE1892 p_ind ignores sealed/pend and common-seed coupling; p_sync MC assumes pend/pend same ticket fills same day and exits same day (unverified; observed 281 all fresh/fresh); "
      "waiting assumes successive aligned rounds independent with p_i redrawn from success-conditioned anchor pool config (earlier-round pools differ, unverified); "
      "unconditional aligned-round sync rate over all diverged aligned rounds not computed (denominator outside 281, unverified); selection: anchor pools conditioned on sync success, small/identical pools over-represented vs all aligned rounds.")

# ================= 1897 tail: shared-rng identical-pool mechanism generality over remaining sync episodes (descriptive only) =================
print("DEF1897 universe=all 1041 uncensored sync episodes (9 arms x30 seeds, 1872/1882); rest760 = term_cat!=neither (terminal idle gap on >=1 side), "
      "neither281 = 1887/1892 subset for anchor comparison; anchor trade = resync (sym,ent,ex) identical by construction; "
      "draw day/pool/route per side from instrumented rerun of ALL 10 arms verified trade-identical to engine (fresh=drawn and bought draw day, pend=sealed-first substitute bought later); "
      "pool_base=cands[draw_b], pool_pert=cands_f[draw_p] earn_filter else cands[draw_p]; identical_pools = ordered lists equal; same_draw = draw_b==draw_p (engine rng(k,t) shared iff same draw day); "
      "deterministic_mechanical = same_draw & identical_pools & same entry rule as baseline (force/stop/earn; pretend/skip entry rule differs); "
      "p_ind=|A cap B|/(|A|*|B|) independent uniform first picks; p_common/p_sync_route under actual mechanism: same_draw common-seed shuffle both sides, diff_draw independent shuffles; "
      "diff_draw and pretend/skip same-draw computed analytically exact from outcome distributions (fresh i in nonsealed:1/|pool|; pend j in nonsealed:(#sealed/|pool|)*(1/#nonsealed); skip no-ticket=#sealed/|pool|; pretend fresh any:1/|pool|), "
      "earn same-draw nonidentical pools by Monte Carlo 10000 fresh seeds/config as 1892 (subset shuffle coupling, no closed form used); deterministic p=1 by construction asserted; "
      "p_common=both sides produce same ticket (any route); p_sync_route=routes equal and ticket equal (1892 definition; cross-route pend/fresh same-ticket fill-day coincidence not in p_sync_route, unverified); "
      "waiting only for same-draw strata: geometric mixture mean(1/p_sync) as 1892, success-conditioned anchor config extrapolated, descriptive; "
      "all episodes conditioned on sync success at anchor (selection); no new params, no threshold scan, no split-half, no pass claim.")
def _run_meta_all(k, arm):
    trig = arm[6:] if arm.startswith("force_") else None
    thr = {"stop8":0.08, "stop12":0.12}.get(arm)
    cand = cands_f if arm == "earn_filter" else cands
    hold=-1; exd=0; plan_exd=0; pend=-1; pend_meta=None; trades=[]; cur=None
    force_due=False; stopped=False
    for t in range(s0, e0+1):
        if hold>=0 and trig and not force_due and t-1>cur['ent'] and EV[trig][t-1,hold]:
            force_due=True
        sellable = (traded[t,hold] and not (dnS_st[t,hold] if trig else dnS[t,hold])) if hold>=0 else False
        if hold>=0 and (t>=exd or force_due) and (sellable or t==e0):
            cur.update(ex=t); trades.append(cur); hold=-1; cur=None; force_due=False; stopped=False
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; exd=plan_exd=t+10; force_due=False; stopped=False
                cur=dict(sym=syms[hold],ent=t,route='pend',draw_t=pend_meta['draw_t'],pool=pend_meta['pool']); pend=-1; pend_meta=None
            if cand[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cand[t]]; pool=cl.copy()
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i] and arm=="pretend_sealed":
                    hold=i; exd=plan_exd=t+10; force_due=False; stopped=False
                    cur=dict(sym=syms[hold],ent=t,route='fresh',draw_t=t,pool=pool)
                elif luS[t,i]:
                    if arm != "skip_sealed":
                        rest=[x for x in cl[1:] if not luS[t,x]]
                        if rest: pend=rest[0]; pend_meta=dict(draw_t=t,pool=pool)
                else:
                    hold=i; exd=plan_exd=t+10; force_due=False; stopped=False
                    cur=dict(sym=syms[hold],ent=t,route='fresh',draw_t=t,pool=pool)
        if thr is not None and hold>=0 and not stopped and cur is not None and cur['ent']<t<plan_exd and traded[t,hold]:
            if P[t,hold]/P[cur['ent'],hold]-1 <= -thr:
                stopped=True; exd=min(exd,t+1)
    return trades
_meta_all={}
for _arm in ARMS:
    for _k in range(30):
        _tr=_run_meta_all(_k,_arm); _orig=res[(_arm,0.005)][2][_k]
        assert [(x['sym'],x['ent'],x['ex']) for x in _tr]==[(x['sym'],x['ent'],x['ex']) for x in _orig],(_arm,_k)
        _meta_all[(_arm,_k)]={(x['sym'],x['ent'],x['ex']):x for x in _tr}
print("CHECKS1897 instrumented_rerun_trades_match_engine=OK arms=all10 seeds=30")
_term={r['ep']:r['term_cat'] for r in ep_rows}
def _outcome_dist(arm_side, pool, t):
    # returns dict (route,ticket)->prob under uniform shuffle, arm sealed rule at draw day t
    n=len(pool); sealed=[x for x in pool if luS[t,x]]; ns=[x for x in pool if not luS[t,x]]
    d={}
    if arm_side=='pretend_sealed':
        for x in pool: d[('fresh',x)]=1.0/n
    elif arm_side=='skip_sealed':
        for x in ns: d[('fresh',x)]=1.0/n
    else:
        for x in ns: d[('fresh',x)]=1.0/n
        if ns and sealed:
            for x in ns: d[('pend',x)]=(len(sealed)/n)*(1.0/len(ns))
    return d
rows1897=[]
for ei,e in enumerate(all_eps):
    if e['censored']: continue
    k=e['seed']; t=e['resync_ent']
    mb=_meta_all[("baseline",k)][(e['sync_b']['sym'],e['sync_b']['ent'],e['sync_b']['ex'])]
    mp=_meta_all[(e['arm'],k)][(e['sync_p']['sym'],e['sync_p']['ent'],e['sync_p']['ex'])]
    A=mb['pool']; B=mp['pool']; db=mb['draw_t']; dp=mp['draw_t']
    assert A==[int(x) for x in cands[db]]
    assert B==[int(x) for x in (cands_f if e['arm']=='earn_filter' else cands)[dp]]
    identical=(A==B); same_draw=(db==dp)
    same_rule=e['arm'] not in ('pretend_sealed','skip_sealed')
    det=bool(same_draw and identical and same_rule)
    if det: cls='det_same_draw_identical_samerule'
    elif same_draw and identical: cls='same_draw_identical_diffrules'
    elif same_draw: cls='same_draw_nonidentical'
    else: cls='diff_draw'
    inter=len(set(A)&set(B))
    r=dict(ep=ei,arm=e['arm'],seed=k,t=t,term=_term[ei],A=A,B=B,db=db,dp=dp,nb=len(A),np_=len(B),inter=inter,
           identical=identical,same_draw=same_draw,det=det,cls=cls,route_b=mb['route'],route_p=mp['route'],
           draw_gap=dp-db,p_ind=inter/(len(A)*len(B)),dur=e['dur'],
           sealed_b=int(sum(bool(luS[db,x]) for x in A)),sealed_p=int(sum(bool(luS[dp,x]) for x in B)))
    if det:
        r['p_common']=1.0; r['p_sync']=1.0; r['method']='deterministic'
    elif same_draw and e['arm']=='earn_filter':
        r['method']='mc_common_seed'  # filled below
    elif same_draw and e['arm'] in ('pretend_sealed','skip_sealed'):
        assert identical
        ns=sum(1 for x in A if not luS[t,x])
        r['p_common']=ns/len(A); r['p_sync']=ns/len(A); r['method']='analytic_samedraw_diffrules'
    elif not same_draw:
        da=_outcome_dist('baseline',A,db); dbd=_outcome_dist(e['arm'],B,dp)
        r['p_sync']=sum(p*dbd.get(key,0.0) for key,p in da.items())
        ta={}; tb={}
        for (rt,x),p in da.items(): ta[x]=ta.get(x,0)+p
        for (rt,x),p in dbd.items(): tb[x]=tb.get(x,0)+p
        r['p_common']=sum(p*tb.get(x,0.0) for x,p in ta.items())
        r['method']='analytic_independent'
    else:
        raise AssertionError(('unhandled',e['arm'],cls))
    rows1897.append(r)
assert len(rows1897)==1041
# MC for earn same-draw nonidentical (common seed), grouped by exact config as 1892
S_MC97=10000
_cfg97={}
for r in rows1897:
    if r['method']=='mc_common_seed':
        key=(tuple(r['A']),tuple(r['B']),tuple(bool(luS[r['t'],x]) for x in r['A']))
        r['cfg97']=key; _cfg97.setdefault(key,[]).append(r)
for ci,(key,rs) in enumerate(sorted(_cfg97.items())):
    A,B,_s=key; t=rs[0]['t']; same_t=same_e=0
    for s in range(S_MC97):
        seed=910000000+ci*100000+s
        a=list(A); np.random.default_rng(seed).shuffle(a); ob=_outcome('baseline',a,t)
        b=list(B); np.random.default_rng(seed).shuffle(b); op=_outcome('earn_filter',b,t)
        same_t+= ob[1] is not None and ob[1]==op[1]
        same_e+= ob[0] is not None and ob==op
    for r in rs: r['p_common']=same_t/S_MC97; r['p_sync']=same_e/S_MC97
print(f"MC1897 earn_samedraw_nonidentical_configs={len(_cfg97)} seeds_per_config={S_MC97} rows={sum(len(v) for v in _cfg97.values())} fresh_seed_base=910000000")
assert all(0<=r['p_sync']<=1 and 0<=r['p_common']<=1 and r['p_sync']<=r['p_common']+1e-12 for r in rows1897)
assert all(r['p_sync']==1.0 for r in rows1897 if r['det'])
_neither97=[r for r in rows1897 if r['term']=='neither']; _rest97=[r for r in rows1897 if r['term']!='neither']
assert len(_neither97)==281 and len(_rest97)==760
assert sum(r['identical'] for r in _neither97)==191, sum(r['identical'] for r in _neither97)
assert sum(r['same_draw'] for r in _neither97)==281
print(f"ANCHOR1897 neither281 identical={sum(r['identical'] for r in _neither97)} det={sum(r['det'] for r in _neither97)} "
      f"p_sync_mean={np.mean([r['p_sync'] for r in _neither97]):.4f} p_ind_mean={np.mean([r['p_ind'] for r in _neither97]):.4f} (1892: identical191/281 p_sync0.7738 p_ind0.3136)")
from collections import Counter as _C97
def _summ97(label,rs):
    if not rs: print(f"MECH1897 {label} n=0"); return
    n=len(rs); sp=sum(r['p_sync'] for r in rs); sdet=sum(r['p_sync'] for r in rs if r['det'])
    cls=_C97(r['cls'] for r in rs); meth=_C97(r['method'] for r in rs); routes=_C97((r['route_b'],r['route_p']) for r in rs)
    print(f"MECH1897 {label} n={n} identical={sum(r['identical'] for r in rs)}({np.mean([r['identical'] for r in rs]):.4f}) "
          f"same_draw={sum(r['same_draw'] for r in rs)}({np.mean([r['same_draw'] for r in rs]):.4f}) "
          f"det={sum(r['det'] for r in rs)}({np.mean([r['det'] for r in rs]):.4f}) "
          f"nb_mean={np.mean([r['nb'] for r in rs]):.4f} np_mean={np.mean([r['np_'] for r in rs]):.4f} "
          f"p_ind_mean={np.mean([r['p_ind'] for r in rs]):.4f} p_ind_med={np.median([r['p_ind'] for r in rs]):.4f} "
          f"p_common_mean={np.mean([r['p_common'] for r in rs]):.4f} p_sync_mean={np.mean([r['p_sync'] for r in rs]):.4f} "
          f"p_sync_med={np.median([r['p_sync'] for r in rs]):.4f} p_sync_p10={np.percentile([r['p_sync'] for r in rs],10):.4f} p_sync_p90={np.percentile([r['p_sync'] for r in rs],90):.4f} "
          f"excess_sync_minus_ind_mean={np.mean([r['p_sync']-r['p_ind'] for r in rs]):.4f} "
          f"sum_p_sync={sp:.2f} det_share_of_sum_p_sync={(sdet/sp if sp else float('nan')):.4f} "
          f"sum_p_ind={sum(r['p_ind'] for r in rs):.2f} dur_med={np.median([r['dur'] for r in rs]):.1f} "
          f"p_sync_eq1={sum(r['p_sync']==1.0 for r in rs)}({np.mean([r['p_sync']==1.0 for r in rs]):.4f}) "
          f"sealed_b_mean={np.mean([r['sealed_b'] for r in rs]):.4f} sealed_p_mean={np.mean([r['sealed_p'] for r in rs]):.4f}")
    print(f"CLASS1897 {label} "+" ".join(f"{c}={cls.get(c,0)}({cls.get(c,0)/n:.4f})" for c in
          ('det_same_draw_identical_samerule','same_draw_identical_diffrules','same_draw_nonidentical','diff_draw'))
          +" routes="+" ".join(f"{a}/{b}={v}" for (a,b),v in sorted(routes.items()))
          +" methods="+" ".join(f"{m}={v}" for m,v in sorted(meth.items())))
for label,sel in [('all1041',lambda r:True),('rest760_termgap',lambda r:r['term']!='neither'),
                  ('neither281',lambda r:r['term']=='neither'),
                  ('term_both',lambda r:r['term']=='both'),('term_only_base',lambda r:r['term']=='only_base'),
                  ('term_only_pert',lambda r:r['term']=='only_pert'),
                  ('rest_same_draw',lambda r:r['term']!='neither' and r['same_draw']),
                  ('rest_diff_draw',lambda r:r['term']!='neither' and not r['same_draw']),
                  ('all_same_draw',lambda r:r['same_draw']),('all_diff_draw',lambda r:not r['same_draw'])]:
    _summ97(label,[r for r in rows1897 if sel(r)])
for arm in ARMS[1:]:
    _summ97(f"arm_{arm}",[r for r in rows1897 if r['arm']==arm])
    _summ97(f"arm_{arm}_rest",[r for r in rows1897 if r['arm']==arm and r['term']!='neither'])
for cls in ('det_same_draw_identical_samerule','same_draw_identical_diffrules','same_draw_nonidentical','diff_draw'):
    _summ97(f"cls_{cls}",[r for r in rows1897 if r['cls']==cls])
    _summ97(f"cls_{cls}_rest",[r for r in rows1897 if r['cls']==cls and r['term']!='neither'])
for label,sel in [('rest_same_draw',lambda r:r['term']!='neither' and r['same_draw']),
                  ('all_same_draw',lambda r:r['same_draw']),('neither281',lambda r:r['term']=='neither')]:
    rs=[r for r in rows1897 if sel(r)]
    print(f"WAIT1897 {label} n={len(rs)} model=independent_uniform {_wait([r['p_ind'] for r in rs])}")
    print(f"WAIT1897 {label} model=actual_mechanism {_wait([r['p_sync'] for r in rs])}")
print(f"DRAWGAP1897 rest760 draw_gap_pert-base[{_q([r['draw_gap'] for r in _rest97])}] "
      f"same_draw_share_by_term="+" ".join(f"{tc}={np.mean([r['same_draw'] for r in rows1897 if r['term']==tc]):.4f}(n={sum(r['term']==tc for r in rows1897)})" for tc in ('both','only_base','only_pert','neither')))
print("TRIALS1897 subset=1041 success-conditioned sync anchors (rest760+neither281), MC only earn same-draw nonidentical configs x10000 (probability estimation), analytic elsewhere, new_param_search=0, episodes non-independent")
print("NOTE1897 anchor pools/draw days conditioned on sync success (small/identical pools and same-draw over-represented vs all diverged rounds, unconditional rate unverified); "
      "p_sync_route excludes cross-route pend/fresh same-ticket fills (observed route pairs in CLASS1897; fill-day coincidence probability unverified); "
      "pend fill/exit deferral assumed identical for same ticket (unverified); earn pubDate semantics unverified (as 1887); censored 38 excluded (no sync anchor).")

# ================= 1902 tail: earn_filter nonidentical-pool sync episodes composition (descriptive only) =================
print("DEF1902 group = rows1897 nonidentical pools (ordered candidate lists differ at sync anchor draw day); "
      "composition by arm/term_cat/route/pool sizes (nb=baseline pool, np=pert pool, removed=nb-np, keep_ratio=np/nb), "
      "p_sync/p_ind/excess distribution (quantiles + fixed descriptive bins [0,.1,.2,.3,.4,.5,.6,1] for p_sync, not a threshold scan), "
      "waiting rounds geometric mixture as 1892/1897 (mean(1/p), success-conditioned anchor config extrapolated); "
      "comparisons: earn_filter identical-pool episodes, earn_filter all, each other arm, other arms pooled, all1041; "
      "no new params, no threshold scan, no split-half, no pass claim, episodes non-independent, success-conditioned selection.")
from collections import Counter as _C02
_g02=[r for r in rows1897 if not r['identical']]
_ei02=[r for r in rows1897 if r['arm']=='earn_filter' and r['identical']]
_ea02=[r for r in rows1897 if r['arm']=='earn_filter']
_oa02=[r for r in rows1897 if r['arm']!='earn_filter']
assert len(_g02)==215 and all(r['arm']=='earn_filter' and r['same_draw'] and r['method']=='mc_common_seed' for r in _g02)
assert all(set(r['B'])<set(r['A']) and r['inter']==r['np_'] and r['nb']>r['np_'] for r in _g02)
assert len(_ei02)==439 and len(_ea02)==654 and len(_oa02)==387 and all(r['identical'] for r in _oa02)
assert sum(r['term']!='neither' for r in _g02)==125 and sum(r['term']=='neither' for r in _g02)==90
assert abs((439+sum(r['p_sync'] for r in _g02))-sum(r['p_sync'] for r in _ea02))<1e-9
assert abs((sum(r['p_sync'] for r in _oa02)+sum(r['p_sync'] for r in _ea02))-sum(r['p_sync'] for r in rows1897))<1e-9
print(f"CHECKS1902 group215_all_earn_samedraw_mc=OK strict_subset_B_in_A=OK earn_identical439+group215=earn654 other_arms387_all_identical=OK sum_p_sync_reconcile=OK")
def _dist02(label,rs):
    if not rs: print(f"DIST1902 {label} n=0"); return
    ps=np.array([r['p_sync'] for r in rs]); pi=np.array([r['p_ind'] for r in rs])
    print(f"DIST1902 {label} n={len(rs)} p_sync[mean={ps.mean():.4f} med={np.median(ps):.4f} p10={np.percentile(ps,10):.4f} p25={np.percentile(ps,25):.4f} p75={np.percentile(ps,75):.4f} p90={np.percentile(ps,90):.4f} min={ps.min():.4f} max={ps.max():.4f}] "
          f"p_ind[mean={pi.mean():.4f} med={np.median(pi):.4f} p10={np.percentile(pi,10):.4f} p90={np.percentile(pi,90):.4f}] "
          f"excess[mean={np.mean(ps-pi):.4f} med={np.median(ps-pi):.4f} p10={np.percentile(ps-pi,10):.4f} p90={np.percentile(ps-pi,90):.4f} share_excess_gt0={np.mean(ps>pi):.4f}] "
          f"p_common_mean={np.mean([r['p_common'] for r in rs]):.4f} common_minus_sync_mean={np.mean([r['p_common']-r['p_sync'] for r in rs]):.4f} "
          f"sum_p_sync={ps.sum():.2f} sum_p_ind={pi.sum():.2f} nb_mean={np.mean([r['nb'] for r in rs]):.4f} np_mean={np.mean([r['np_'] for r in rs]):.4f} "
          f"dur[med={np.median([r['dur'] for r in rs]):.1f} p10={np.percentile([r['dur'] for r in rs],10):.1f} p90={np.percentile([r['dur'] for r in rs],90):.1f}]")
    print(f"WAIT1902 {label} n={len(rs)} model=independent_uniform {_wait(pi)}")
    print(f"WAIT1902 {label} model=actual_mechanism {_wait(ps)}")
# composition of the 215
print("COMP1902 group215 by_arm="+str(dict(_C02(r['arm'] for r in _g02)))+
      " by_term="+" ".join(f"{k}={v}({v/215:.4f})" for k,v in sorted(_C02(r['term'] for r in _g02).items()))+
      " routes="+" ".join(f"{a}/{b}={v}" for (a,b),v in sorted(_C02((r['route_b'],r['route_p']) for r in _g02).items()))+
      f" seeds_present={len(set(r['seed'] for r in _g02))}/30 seed_count_min={min(_C02(r['seed'] for r in _g02).values())} seed_count_max={max(_C02(r['seed'] for r in _g02).values())}")
print(f"POOL1902 group215 nb[{_q([r['nb'] for r in _g02])}] np[{_q([r['np_'] for r in _g02])}] removed_nb_minus_np[{_q([r['nb']-r['np_'] for r in _g02])}] "
      f"keep_ratio_np_over_nb[{_q([r['np_']/r['nb'] for r in _g02])}] sealed_b[{_q([r['sealed_b'] for r in _g02])}] sealed_p[{_q([r['sealed_p'] for r in _g02])}] "
      f"removed_exact="+" ".join(f"{k}={v}" for k,v in sorted(_C02(r['nb']-r['np_'] for r in _g02).items()))+
      f" nb_exact="+" ".join(f"{k}={v}" for k,v in sorted(_C02(r['nb'] for r in _g02).items()))+
      f" np_exact="+" ".join(f"{k}={v}" for k,v in sorted(_C02(r['np_'] for r in _g02).items())))
_bins02=[0,0.1,0.2,0.3,0.4,0.5,0.6,1.0000001]
_h02,_=np.histogram([r['p_sync'] for r in _g02],bins=_bins02)
print("HIST1902 group215 p_sync_fixed_bins "+" ".join(f"[{_bins02[i]:.1f},{_bins02[i+1]:.1f})={_h02[i]}({_h02[i]/215:.4f})" for i in range(len(_h02))))
# MC se of group mean p_sync (configs share estimate, as 1892)
_var02=0.0
for _key in set(r['cfg97'] for r in _g02):
    _w=sum(1 for r in _g02 if r['cfg97']==_key); _p=next(r['p_sync'] for r in _g02 if r['cfg97']==_key)
    _var02+=(_w/len(_g02))**2*_p*(1-_p)/S_MC97
print(f"MCSE1902 group215 configs={len(set(r['cfg97'] for r in _g02))} seeds_per_config={S_MC97} p_sync_mean_mc_se={np.sqrt(_var02):.4f}")
_dist02('group215_earn_nonidentical',_g02)
_dist02('group125_rest_termgap',[r for r in _g02 if r['term']!='neither'])
_dist02('group90_neither',[r for r in _g02 if r['term']=='neither'])
for _tc in ('both','only_base','only_pert','neither'):
    _dist02(f'group_term_{_tc}',[r for r in _g02 if r['term']==_tc])
for _rem in sorted(set(r['nb']-r['np_'] for r in _g02)):
    _dist02(f'group_removed_{_rem}',[r for r in _g02 if r['nb']-r['np_']==_rem])
# comparisons: identical earn, earn all, other arms each + pooled, all
_dist02('earn_identical439',_ei02)
_dist02('earn_all654',_ea02)
for _arm in ARMS[1:]:
    if _arm!='earn_filter': _dist02(f'arm_{_arm}',[r for r in rows1897 if r['arm']==_arm])
_dist02('other_arms_pooled387',_oa02)
_dist02('all1041',rows1897)
print(f"SHARE1902 group215 share_of_earn654={215/654:.4f} share_of_all1041={215/1041:.4f} "
      f"sum_p_sync_group={sum(r['p_sync'] for r in _g02):.2f} share_of_earn_sum_p_sync={sum(r['p_sync'] for r in _g02)/sum(r['p_sync'] for r in _ea02):.4f} "
      f"share_of_all_sum_p_sync={sum(r['p_sync'] for r in _g02)/sum(r['p_sync'] for r in rows1897):.4f} "
      f"deficit_vs_deterministic215={215-sum(r['p_sync'] for r in _g02):.2f} "
      f"earn_deficit_vs_654={654-sum(r['p_sync'] for r in _ea02):.2f} all_deficit_vs_1041={1041-sum(r['p_sync'] for r in rows1897):.2f}")
print("TRIALS1902 subset=215 nonidentical-pool sync anchors of 1041 (all earn_filter), MC inherited from 1897 configs x10000 (probability estimation), new_param_search=0, episodes non-independent")
print("NOTE1902 success-conditioned anchor sample: p_sync/waiting describe redraw of these anchor configs, not unconditional sync rate over all diverged rounds (unverified); "
      "waiting extrapolates anchor config to successive rounds (earlier-round pools differ, unverified); pend/pend same-ticket fill/exit assumed identical (unverified, 1 of 215); "
      "earn pubDate semantics unverified (as 1887); censored 38 excluded; other arms have zero nonidentical episodes by construction (shared candidate pool), comparison is compositional not causal.")

# ================= 1907 tail: overlap composition of the 215 nonidentical earn pools and the mechanical ceiling of p_sync max 0.5115 (descriptive only) =================
# Definitions fixed before running. Group = 1902 group215 (rows1897 nonidentical pools, all earn_filter, B strict subset of A).
# Overlap: jaccard=|A cap B|/|A cup B| (=np/nb under subset), overlap_min=|A cap B|/min(|A|,|B|) (=1 under subset),
# size_diff=|nb-np|=removed. Removed positions = 0-based indices in ordered A of A\B (mechanical descriptor of shuffle alignment).
# Mechanical ceiling (any coupling of the two marginal outcome distributions, common-seed shuffle included):
#   P(same outcome o summed) = sum_o P(both=o) <= sum_o min(P_base(o), P_earn(o)) =: ceil_route,
# outcome o=(route,ticket) with marginals from _outcome_dist; no-sealed special case: fresh uniform => ceil=np/nb=jaccard.
# ceil_ticket = same bound aggregated over route (for p_common). p_sync is the 1897 MC estimate (10000 seeds/config),
# so p_sync may exceed ceil_route by MC noise; excess is reported in MC standard-error units se=sqrt(ceil*(1-ceil)/10000).
# No new params, no threshold scan (fixed descriptive bins / exact-value tables only), no split-half, no pass claim.
print("DEF1907 group=1902 group215 nonidentical earn pools (B strict subset of A); jaccard=inter/(nb+np-inter)=np/nb, "
      "overlap_min=inter/min(nb,np), size_diff=abs(nb-np)=removed, removed_pos=0-based indices of A\\B in ordered A; "
      "ceil_route=sum_o min(P_base(o),P_earn(o)) over o=(route,ticket) marginals (_outcome_dist), an upper bound for ANY coupling "
      "incl common-seed shuffle, no-sealed case ceil_route=np/nb=jaccard; ceil_ticket=same bound route-aggregated; "
      "p_sync=1897 MC estimate 10000 seeds/config, excess over ceiling judged vs MC se=sqrt(ceil*(1-ceil)/10000); "
      "correlations Pearson+Spearman descriptive, episodes non-independent and success-conditioned; no new params, no threshold scan, no split-half, no pass claim.")
_g07=_g02
for r in _g07:
    _setB=set(r['B'])
    r['jac07']=r['inter']/(r['nb']+r['np_']-r['inter'])
    r['ovmin07']=r['inter']/min(r['nb'],r['np_'])
    r['diff07']=abs(r['nb']-r['np_'])
    r['rempos07']=[i for i,x in enumerate(r['A']) if x not in _setB]
    _da=_outcome_dist('baseline',r['A'],r['t']); _dp=_outcome_dist('earn_filter',r['B'],r['t'])
    r['ceil07']=sum(min(_da.get(k,0.0),_dp.get(k,0.0)) for k in set(_da)|set(_dp))
    _ta={}; _tp={}
    for (rt,x),p in _da.items(): _ta[x]=_ta.get(x,0)+p
    for (rt,x),p in _dp.items(): _tp[x]=_tp.get(x,0)+p
    r['ceilt07']=sum(min(_ta.get(k,0.0),_tp.get(k,0.0)) for k in set(_ta)|set(_tp))
    r['se07']=float(np.sqrt(max(r['ceil07']*(1-r['ceil07']),0.0)/S_MC97)) if r['ceil07']>0 else 0.0
    r['z07']=(r['p_sync']-r['ceil07'])/r['se07'] if r['se07']>0 else 0.0
# anchors from 1902 (must reproduce)
_ps07=np.array([r['p_sync'] for r in _g07],float)
_wait07=float(np.mean(1.0/_ps07)); _def07=215-float(_ps07.sum())
assert len(_g07)==215 and all(r['arm']=='earn_filter' for r in _g07)
assert round(215/654*100,2)==32.87 and round(float(_ps07.mean()),4)==0.3517
assert round(_wait07,3)==3.685 and round(_def07,2)==139.39 and round(float(_ps07.max()),4)==0.5115
assert all(r['p_sync']==1.0 for r in _oa02) and round(float(np.mean([r['p_sync'] for r in _oa02])),4)==1.0000
assert all(r['p_sync']==1.0 for r in _ei02)
assert all(r['inter']==r['np_'] and set(r['B'])<set(r['A']) for r in _g07)
assert all(abs(r['jac07']-r['np_']/r['nb'])<1e-12 and r['ovmin07']==1.0 and r['diff07']==r['nb']-r['np_'] for r in _g07)
assert all(abs(r['p_ind']-1.0/r['nb'])<1e-12 for r in _g07)
print(f"CHECKS1907 anchors group215_all_earn=OK share_of_earn654={215/654:.4f}({215/654*100:.2f}%) p_sync_mean={_ps07.mean():.4f} "
      f"wait_mean={_wait07:.3f} deficit_vs_deterministic={_def07:.2f} p_sync_max={_ps07.max():.4f} "
      f"other_arms387_p_sync_mean={np.mean([r['p_sync'] for r in _oa02]):.4f} earn_identical439_p_sync_mean={np.mean([r['p_sync'] for r in _ei02]):.4f} "
      f"subset_jac_eq_np_over_nb=OK overlap_min_all_1=OK p_ind_eq_1_over_nb=OK")
def _q07(a):
    a=np.array(a,float)
    return (f"n={len(a)} mean={a.mean():.4f} sd={a.std(ddof=1):.4f} min={a.min():.4f} p5={np.percentile(a,5):.4f} p10={np.percentile(a,10):.4f} "
            f"p25={np.percentile(a,25):.4f} med={np.median(a):.4f} p75={np.percentile(a,75):.4f} p90={np.percentile(a,90):.4f} "
            f"p95={np.percentile(a,95):.4f} p99={np.percentile(a,99):.4f} max={a.max():.4f}")
print(f"OVERLAP1907 jaccard[{_q07([r['jac07'] for r in _g07])}]")
print(f"OVERLAP1907 overlap_min[{_q07([r['ovmin07'] for r in _g07])}] distinct={sorted(set(r['ovmin07'] for r in _g07))}")
print(f"OVERLAP1907 size_diff[{_q07([r['diff07'] for r in _g07])}] exact="+" ".join(f"{k}={v}({v/215:.4f})" for k,v in sorted(_C02(r['diff07'] for r in _g07).items())))
print(f"OVERLAP1907 nb[{_q07([r['nb'] for r in _g07])}] np_inter[{_q07([r['np_'] for r in _g07])}] union_eq_nb=OK")
print(f"CEIL1907 ceil_route[{_q07([r['ceil07'] for r in _g07])}] ceil_ticket_mean={np.mean([r['ceilt07'] for r in _g07]):.4f} "
      f"ceil_minus_jac[mean={np.mean([r['ceil07']-r['jac07'] for r in _g07]):.4f} min={min(r['ceil07']-r['jac07'] for r in _g07):.4f} max={max(r['ceil07']-r['jac07'] for r in _g07):.4f}] "
      f"episodes_with_sealed_any={sum(r['sealed_b']+r['sealed_p']>0 for r in _g07)}")
print(f"PSYNC1907 episode_weighted[{_q07(_ps07)}] ge_0.5={int((_ps07>=0.5).sum())}({float((_ps07>=0.5).mean()):.4f}) gt_0.5={int((_ps07>0.5).sum())} "
      f"distinct_values={len(set(_ps07.tolist()))} sum={_ps07.sum():.2f}")
print(f"GAP1907 ceil_minus_p_sync[{_q07([r['ceil07']-r['p_sync'] for r in _g07])}] ratio_p_over_ceil[{_q07([r['p_sync']/r['ceil07'] if r['ceil07']>0 else np.nan for r in _g07])}] "
      f"p_gt_ceil={sum(r['p_sync']>r['ceil07'] for r in _g07)} p_gt_ceil_plus_2se={sum(r['z07']>2 for r in _g07)} p_gt_ceil_plus_3se={sum(r['z07']>3 for r in _g07)} "
      f"max_excess={max(r['p_sync']-r['ceil07'] for r in _g07):.4f} max_z={max(r['z07'] for r in _g07):.2f}")
# exact jaccard value table
for _j in sorted(set(round(r['jac07'],6) for r in _g07)):
    _rs=[r for r in _g07 if round(r['jac07'],6)==_j]
    print(f"JACEXACT1907 jac={_j:.4f} n={len(_rs)}({len(_rs)/215:.4f}) nb_np="+" ".join(f"{k[0]}/{k[1]}:{v}" for k,v in sorted(_C02((r['nb'],r['np_']) for r in _rs).items()))
          +f" p_sync_mean={np.mean([r['p_sync'] for r in _rs]):.4f} p_sync_min={min(r['p_sync'] for r in _rs):.4f} p_sync_max={max(r['p_sync'] for r in _rs):.4f} ceil_mean={np.mean([r['ceil07'] for r in _rs]):.4f}")
# fixed descriptive jaccard quarter bins
for _lo,_hi in [(0.0,0.25),(0.25,0.5),(0.5,0.75),(0.75,1.0000001)]:
    _rs=[r for r in _g07 if _lo<=r['jac07']<_hi]
    if _rs:
        print(f"JACBIN1907 jac[{_lo:.2f},{min(_hi,1.0):.2f}) n={len(_rs)}({len(_rs)/215:.4f}) jac_mean={np.mean([r['jac07'] for r in _rs]):.4f} "
              f"p_sync_mean={np.mean([r['p_sync'] for r in _rs]):.4f} p_sync_med={np.median([r['p_sync'] for r in _rs]):.4f} p_sync_max={max(r['p_sync'] for r in _rs):.4f} "
              f"ceil_mean={np.mean([r['ceil07'] for r in _rs]):.4f} nb_mean={np.mean([r['nb'] for r in _rs]):.4f} diff_mean={np.mean([r['diff07'] for r in _rs]):.4f}")
    else:
        print(f"JACBIN1907 jac[{_lo:.2f},{min(_hi,1.0):.2f}) n=0")
# size_diff exact table
for _d in sorted(set(r['diff07'] for r in _g07)):
    _rs=[r for r in _g07 if r['diff07']==_d]
    print(f"DIFF1907 size_diff={_d} n={len(_rs)}({len(_rs)/215:.4f}) jac_mean={np.mean([r['jac07'] for r in _rs]):.4f} jac_min={min(r['jac07'] for r in _rs):.4f} jac_max={max(r['jac07'] for r in _rs):.4f} "
          f"p_sync_mean={np.mean([r['p_sync'] for r in _rs]):.4f} p_sync_med={np.median([r['p_sync'] for r in _rs]):.4f} p_sync_max={max(r['p_sync'] for r in _rs):.4f} "
          f"ceil_mean={np.mean([r['ceil07'] for r in _rs]):.4f} nb_mean={np.mean([r['nb'] for r in _rs]):.4f} np_mean={np.mean([r['np_'] for r in _rs]):.4f}")
# correlations (descriptive)
def _corr07(label,rs,key):
    x=np.array([r[key] for r in rs],float); y=np.array([r['p_sync'] for r in rs],float)
    if len(set(x.tolist()))<2:
        print(f"CORR1907 {label} n={len(rs)} x_constant={x[0]:.4f} pearson=undefined spearman=undefined"); return
    print(f"CORR1907 {label} n={len(rs)} pearson={np.corrcoef(x,y)[0,1]:.4f} spearman={stats.spearmanr(x,y).statistic:.4f}")
_corr07('p_sync_vs_jaccard_all215',_g07,'jac07')
_corr07('p_sync_vs_overlap_min_all215',_g07,'ovmin07')
_corr07('p_sync_vs_size_diff_all215',_g07,'diff07')
_corr07('p_sync_vs_nb_all215',_g07,'nb')
_corr07('p_sync_vs_np_all215',_g07,'np_')
_corr07('p_sync_vs_ceil_route_all215',_g07,'ceil07')
_corr07('p_sync_vs_p_ind_all215',_g07,'p_ind')
_corr07('p_sync_vs_jaccard_removed1',[r for r in _g07 if r['diff07']==1],'jac07')
_corr07('p_sync_vs_nb_removed1',[r for r in _g07 if r['diff07']==1],'nb')
_rs07=[r for r in _g07]
_x07=np.array([r['rempos07'][0] for r in _rs07],float); _y07=np.array([r['p_sync'] for r in _rs07],float)
print(f"CORR1907 p_sync_vs_first_removed_pos_all215 n=215 pearson={np.corrcoef(_x07,_y07)[0,1]:.4f} spearman={stats.spearmanr(_x07,_y07).statistic:.4f}")
_x07=np.array([np.mean(r['rempos07']) for r in _rs07],float)
print(f"CORR1907 p_sync_vs_mean_removed_pos_all215 n=215 pearson={np.corrcoef(_x07,_y07)[0,1]:.4f} spearman={stats.spearmanr(_x07,_y07).statistic:.4f}")
# config level (37 MC configs; episodes sharing a config share p_sync estimate)
_cfg07={}
for r in _g07: _cfg07.setdefault(r['cfg97'],[]).append(r)
_cfgrows07=sorted(_cfg07.values(),key=lambda rs:-rs[0]['p_sync'])
print(f"CONFIG1907 configs={len(_cfg07)} episodes_per_config[min={min(len(v) for v in _cfg07.values())} med={np.median([len(v) for v in _cfg07.values()]):.1f} max={max(len(v) for v in _cfg07.values())}] "
      f"config_p_sync[{_q07([v[0]['p_sync'] for v in _cfg07.values()])}] config_jac_max={max(v[0]['jac07'] for v in _cfg07.values()):.4f} config_ceil_max={max(v[0]['ceil07'] for v in _cfg07.values()):.4f}")
for _rank,_rs in enumerate(_cfgrows07[:10],1):
    r=_rs[0]
    print(f"TOPCFG1907 rank={_rank} n_episodes={len(_rs)} p_sync={r['p_sync']:.4f} nb={r['nb']} np_inter={r['np_']} union={r['nb']} jaccard={r['jac07']:.4f} overlap_min={r['ovmin07']:.4f} "
          f"size_diff={r['diff07']} removed_pos={r['rempos07']} sealed_b={r['sealed_b']} sealed_p={r['sealed_p']} ceil_route={r['ceil07']:.4f} ceil_ticket={r['ceilt07']:.4f} "
          f"excess={r['p_sync']-r['ceil07']:+.4f} mc_se_at_ceil={r['se07']:.4f} z={r['z07']:+.2f} p_ind={r['p_ind']:.4f} seeds={sorted(set(x['seed'] for x in _rs))} terms={dict(_C02(x['term'] for x in _rs))}")
# max episodes in full
_pmax07=float(_ps07.max())
for r in [x for x in _g07 if x['p_sync']==_pmax07]:
    print(f"MAXEP1907 ep={r['ep']} seed={r['seed']} term={r['term']} anchor_day={days[r['t']]} route={r['route_b']}/{r['route_p']} nb={r['nb']} np_inter={r['np_']} union={r['nb']} "
          f"jaccard={r['jac07']:.4f} overlap_min={r['ovmin07']:.4f} size_diff={r['diff07']} removed_pos={r['rempos07']} sealed_b={r['sealed_b']} sealed_p={r['sealed_p']} "
          f"p_sync_mc={r['p_sync']:.4f} p_common_mc={r['p_common']:.4f} p_ind={r['p_ind']:.4f} ceil_route={r['ceil07']:.4f} ceil_ticket={r['ceilt07']:.4f} "
          f"excess_over_ceil={r['p_sync']-r['ceil07']:+.4f} mc_se_at_ceil={r['se07']:.4f} z={r['z07']:+.2f} mc_seeds_per_config={S_MC97} "
          f"episodes_sharing_config={len(_cfg07[r['cfg97']])} dur={r['dur']}")
# highest-jaccard episodes: does the ceiling bind there?
_jmax07=max(r['jac07'] for r in _g07)
_rs=[r for r in _g07 if r['jac07']==_jmax07]
print(f"HIGHJAC1907 jac_max={_jmax07:.4f} n={len(_rs)} nb_np={sorted(set((r['nb'],r['np_']) for r in _rs))} p_sync_values={sorted(set(round(r['p_sync'],4) for r in _rs))} "
      f"p_sync_mean={np.mean([r['p_sync'] for r in _rs]):.4f} ceil_values={sorted(set(round(r['ceil07'],4) for r in _rs))} removed_pos={sorted(set(tuple(r['rempos07']) for r in _rs))}")
# nb=2/np=1 block: true p_sync is exactly the ceiling by construction (B single ticket)
_rs=[r for r in _g07 if r['nb']==2 and r['np_']==1]
print(f"BLOCK1907 nb2_np1 n={len(_rs)}({len(_rs)/215:.4f}) jac=0.5000 ceil_values={sorted(set(round(r['ceil07'],4) for r in _rs))} "
      f"p_sync_mean={np.mean([r['p_sync'] for r in _rs]):.4f} p_sync_min={min(r['p_sync'] for r in _rs):.4f} p_sync_max={max(r['p_sync'] for r in _rs):.4f} "
      f"configs={len(set(r['cfg97'] for r in _rs))} sealed_any={sum(r['sealed_b']+r['sealed_p']>0 for r in _rs)}")
_rs=[r for r in _g07 if r['np_']==1]
print(f"BLOCK1907 np1 n={len(_rs)}({len(_rs)/215:.4f}) jac_mean={np.mean([r['jac07'] for r in _rs]):.4f} ceil_mean={np.mean([r['ceil07'] for r in _rs]):.4f} "
      f"p_sync_mean={np.mean([r['p_sync'] for r in _rs]):.4f} ratio_p_over_ceil_mean={np.mean([r['p_sync']/r['ceil07'] for r in _rs]):.4f} configs={len(set(r['cfg97'] for r in _rs))}")
_r07=_cfgrows07[0][0]; _sep07=float(np.sqrt(_r07['p_sync']*(1-_r07['p_sync'])/S_MC97))
print(f"MAXCFG1907 p_sync_mc={_r07['p_sync']:.4f} mc_se_at_p={_sep07:.4f} excess_over_0.5={_r07['p_sync']-0.5:+.4f} z_vs_0.5={(_r07['p_sync']-0.5)/_sep07:+.2f} "
      f"gap_to_ceil={_r07['ceil07']-_r07['p_sync']:.4f} gap_in_mc_se={(_r07['ceil07']-_r07['p_sync'])/_sep07:.1f} next_config_p_sync={_cfgrows07[1][0]['p_sync']:.4f} "
      f"configs_p_gt_0.5={sum(v[0]['p_sync']>0.5 for v in _cfg07.values())}/{len(_cfg07)} episodes_p_gt_0.5={int((_ps07>0.5).sum())}/215")
print("TRIALS1907 subset=215 nonidentical-pool sync anchors of 1041 (all earn_filter), MC inherited from 1897 configs x10000 (probability estimation), new_param_search=0, episodes non-independent")
print("NOTE1907 ceil_route is a marginal-coupling upper bound, not the exact common-seed Fisher-Yates probability (exact closed form for numpy shuffle coupling unverified/not used); "
      "p_sync above ceil_route can only be MC estimation noise; success-conditioned anchor sample, unconditional overlap distribution over all diverged rounds unverified; "
      "pend/pend same-ticket fill/exit assumed identical (unverified, 1 of 215); earn pubDate semantics unverified (as 1887); censored 38 excluded.")

# ================= 1912 tail: exact enumeration of common-rng shuffle coupling for nb<=5 configs (descriptive only) =================
# Definitions fixed before running. Group/configs = 1907 group215 nonidentical earn pools, 37 MC configs
# (cfg97 = ordered A, ordered B, sealed flags of A; p_sync MC = 1897 estimate, 10000 seeds/config).
# Subset: configs with nb=|A|<=5 (all their episodes). Exact p_sync under the actual shuffle mechanism:
# numpy Generator.shuffle is backward Fisher-Yates (i=n-1..1, swap x[i] with x[j], j uniform in [0,i]);
# its bounded draw is mask-rejection: mask=2^ceil(log2(bound))-1 (bound=i+1), j=word & mask, reject
# (consume next word) if j>=bound. Shared seed => both sides consume the SAME iid word sequence,
# paired by word index (lockstep): at each word, each unfinished side accepts/rejects by its own
# bound/mask; a side that finished ignores later words. Exact enumeration: at each joint state
# (A order, iA, B order, iB) enumerate all equally weighted low-bit word values w=0..max(maskA,maskB);
# words where neither side accepts are self-loops, eliminated geometrically exactly:
#   p(state) = sum_{w: next!=state} p(next) / (n_words - n_selfloop_words),
# computed in exact rational arithmetic (Fraction). Each side's marginal permutation is uniform
# (all nb! resp. np! permutations equally weighted; verified below against _outcome_dist), but the
# JOINT pair is not independent and not the random-key/subset-order coupling (which would give the
# 1907 ceiling np/nb). Outcome o=(route,ticket) as 1897/1907: fresh if first non-sealed, else pend
# first non-sealed of the rest, else no ticket; p_sync_exact=P(oA==oB, ticket exists).
# MC comparison: diff=p_sync_MC-p_sync_exact, MC se=sqrt(p_exact(1-p_exact)/10000), z=diff/se.
# No new params, no threshold scan, no rule change, no split-half, no pass claim.
print("DEF1912 subset=nb<=5 configs of 1907 group215 (37 MC configs, p_sync MC 10000 seeds/config); "
      "exact p_sync by rational enumeration of common-seed numpy shuffle mechanism: backward Fisher-Yates, "
      "bounded draw mask-rejection (mask=2^ceil(log2(bound))-1, j=word&mask, reject j>=bound consuming next word), "
      "same iid word sequence both sides paired by word index, all equally weighted low-bit word values enumerated per joint state, "
      "both-reject self-loops eliminated geometrically, Fraction arithmetic; marginal permutations uniform (checked vs _outcome_dist), "
      "joint coupling is shuffle-specific (not random-key subset order, which would give ceiling np/nb); "
      "diff=MC-exact, se=sqrt(p_exact(1-p_exact)/10000), z=diff/se; descriptive only, no threshold scan, no pass claim.")
print(f"ENV1912 numpy_version={np.__version__}")
from fractions import Fraction as _Frac12
from functools import lru_cache as _lru12
def _mask12(bound):
    return (1 << (bound - 1).bit_length()) - 1
assert [_mask12(b) for b in (2,3,4,5)] == [1,3,3,7]
def _outcome12(lst, sealed):
    i = lst[0]
    if not sealed[i]: return ('fresh', i)
    rest = [x for x in lst[1:] if not sealed[x]]
    return ('pend', rest[0]) if rest else (None, None)
def _exact_sync12(A, B, sealed):
    @ _lru12(maxsize=None)
    def p(sA, iA, sB, iB):
        if iA == 0 and iB == 0:
            oA = _outcome12(sA, sealed); oB = _outcome12(sB, sealed)
            return _Frac12(1) if (oA[0] is not None and oA == oB) else _Frac12(0)
        masks = ([_mask12(iA+1)] if iA > 0 else []) + ([_mask12(iB+1)] if iB > 0 else [])
        total = max(masks) + 1; selfloop = 0; s = _Frac12(0)
        for w in range(total):
            nA, niA, nB, niB = list(sA), iA, list(sB), iB
            if iA > 0:
                j = w & _mask12(iA+1)
                if j < iA + 1: nA[iA], nA[j] = nA[j], nA[iA]; niA = iA - 1
            if iB > 0:
                j = w & _mask12(iB+1)
                if j < iB + 1: nB[iB], nB[j] = nB[j], nB[iB]; niB = iB - 1
            nxt = (tuple(nA), niA, tuple(nB), niB)
            if nxt == (sA, iA, sB, iB): selfloop += 1
            else: s += p(*nxt)
        return s / (total - selfloop)
    val = p(tuple(A), len(A)-1, tuple(B), len(B)-1)
    return val, p.cache_info().currsize
def _exact_marginal12(pool, sealed):
    # exact outcome distribution of one shuffle alone (uniform-permutation check)
    @ _lru12(maxsize=None)
    def dist(s, i):
        if i == 0:
            return ((_outcome12(s, sealed), _Frac12(1)),)
        mask = _mask12(i+1); total = mask + 1; selfloop = 0; acc = {}
        for w in range(total):
            j = w & mask
            if j >= i + 1: selfloop += 1; continue
            n = list(s); n[i], n[j] = n[j], n[i]
            for o, pr in dist(tuple(n), i-1): acc[o] = acc.get(o, _Frac12(0)) + pr
        return tuple(sorted(((o, pr / (total - selfloop)) for o, pr in acc.items()), key=lambda kv: str(kv[0])))
    return dict(dist(tuple(pool), len(pool)-1))
# anchors from 1907 (must reproduce before any new number)
assert len(_g07) == 215 and round(float(_ps07.mean()), 4) == 0.3517 and round(float(_ps07.max()), 4) == 0.5115
_maxrs12 = [r for r in _g07 if r['p_sync'] == _pmax07]
assert len(_maxrs12) == 10 and all(r['nb'] == 4 and r['np_'] == 3 and r['rempos07'] == [2] for r in _maxrs12)
assert all(abs(r['ceil07'] - 0.7500) < 1e-12 for r in _maxrs12)
print(f"ANCHOR1912 group215_all_earn=OK p_sync_mean={_ps07.mean():.4f} p_sync_max={_ps07.max():.4f} "
      f"max_config_episodes={len(_maxrs12)} nb=4 np=3 removed_pos=[2] ceil={_maxrs12[0]['ceil07']:.4f} (1907 anchors reproduced)")
_cfg12 = {k: v for k, v in _cfg07.items() if v[0]['nb'] <= 5}
_eps12 = [r for r in _g07 if r['nb'] <= 5]
print(f"SUBSET1912 nb_le5_configs={len(_cfg12)}/37 nb_le5_episodes={len(_eps12)}/215 "
      f"nb_exact=" + " ".join(f"{k}={v}" for k, v in sorted(_C02(r['nb'] for r in _eps12).items())) +
      f" configs_by_nb=" + " ".join(f"{k}={v}" for k, v in sorted(_C02(v[0]['nb'] for v in _cfg12.values()).items())))
_rows12 = []
_marg_maxdiff12 = 0.0
for key, rs in _cfg12.items():
    r = rs[0]; A, B = list(r['A']), list(r['B'])
    sealed = {x: bool(luS[r['t'], x]) for x in A}
    assert key[2] == tuple(sealed[x] for x in A)
    exact, nstates = _exact_sync12(A, B, sealed)
    # marginal uniform-permutation check vs analytic _outcome_dist (both sides)
    for pool, arm_side in ((A, 'baseline'), (B, 'earn_filter')):
        md = _exact_marginal12(pool, sealed); ad = _outcome_dist(arm_side, pool, r['t'])
        for o in set(md) | set(ad):
            _marg_maxdiff12 = max(_marg_maxdiff12, abs(float(md.get(o, _Frac12(0))) - ad.get(o, 0.0)))
    pe = float(exact); pmc = float(r['p_sync'])
    se = float(np.sqrt(pe * (1 - pe) / S_MC97)) if 0 < pe < 1 else 0.0
    _rows12.append(dict(key=key, rs=rs, n_ep=len(rs), nb=r['nb'], np_=r['np_'], rempos=list(r['rempos07']),
                        sealed_pos=[i for i, x in enumerate(A) if sealed[x]],
                        exact=exact, pe=pe, pmc=pmc, diff=pmc - pe, se=se,
                        z=((pmc - pe) / se if se > 0 else 0.0), ceil=float(r['ceil07']), nstates=nstates))
_rows12.sort(key=lambda d: (d['nb'], d['np_'], d['rempos'], d['sealed_pos'], -d['n_ep']))
for ci, d in enumerate(_rows12, 1):
    d['cid'] = ci
    print(f"CFG1912 cid={ci} n_episodes={d['n_ep']} nb={d['nb']} np={d['np_']} removed_pos={d['rempos']} sealed_pos={d['sealed_pos']} "
          f"p_exact={d['exact']}={d['pe']:.6f} p_mc={d['pmc']:.4f} diff_mc_minus_exact={d['diff']:+.4f} mc_se={d['se']:.4f} z={d['z']:+.2f} "
          f"ceil={d['ceil']:.4f} exact_over_ceil={d['pe']/d['ceil']:.4f} joint_states={d['nstates']}")
assert all(0.0 <= d['pe'] <= d['ceil'] + 1e-12 for d in _rows12)
assert _marg_maxdiff12 < 1e-12, _marg_maxdiff12
_maxd12 = [d for d in _rows12 if d['pmc'] == _pmax07]
assert len(_maxd12) == 1 and _maxd12[0]['n_ep'] == 10
_md = _maxd12[0]
assert _md['exact'] == _Frac12(49, 96), _md['exact']
print(f"MAXCFG1912 cid={_md['cid']} n_episodes=10 nb=4 np=3 removed_pos=[2] sealed_pos={_md['sealed_pos']} "
      f"p_exact={_md['exact']}={_md['pe']:.6f} p_mc={_md['pmc']:.4f} diff={_md['diff']:+.4f} mc_se={_md['se']:.4f} z={_md['z']:+.2f} "
      f"ceil=0.7500 gap_exact_to_ceil={0.75-_md['pe']:.4f} excess_exact_over_0.5={_md['pe']-0.5:+.4f}")
def _summ12(label, ds):
    # ds: config rows; episode-weighted via n_ep, config-weighted plain
    nep = sum(d['n_ep'] for d in ds)
    we = lambda f: sum(d['n_ep'] * f(d) for d in ds) / nep
    ce = lambda f: float(np.mean([f(d) for d in ds]))
    zs = np.array([d['z'] for d in ds]); diffs = np.array([d['diff'] for d in ds])
    print(f"SUMM1912 {label} configs={len(ds)} episodes={nep} "
          f"exact_mean_epw={we(lambda d: d['pe']):.4f} mc_mean_epw={we(lambda d: d['pmc']):.4f} diff_mean_epw={we(lambda d: d['diff']):+.4f} "
          f"exact_mean_cfgw={ce(lambda d: d['pe']):.4f} mc_mean_cfgw={ce(lambda d: d['pmc']):.4f} diff_mean_cfgw={ce(lambda d: d['diff']):+.4f} "
          f"diff_min={diffs.min():+.4f} diff_max={diffs.max():+.4f} max_abs_diff={np.abs(diffs).max():.4f} "
          f"rms_diff={np.sqrt(np.mean(diffs**2)):.4f} mean_mc_se_cfgw={ce(lambda d: d['se']):.4f} "
          f"max_abs_z={np.abs(zs).max():.2f} z_gt2={int((np.abs(zs)>2).sum())} z_gt3={int((np.abs(zs)>3).sum())} "
          f"sum_z2={float((zs**2).sum()):.2f} sum_z2_per_config={float((zs**2).mean()):.4f} "
          f"exact_max={max(d['pe'] for d in ds):.4f} mc_max={max(d['pmc'] for d in ds):.4f}")
_summ12('nb_le5_all', _rows12)
for _nb in sorted(set(d['nb'] for d in _rows12)):
    _summ12(f'nb_eq_{_nb}', [d for d in _rows12 if d['nb'] == _nb])
for _np in sorted(set(d['np_'] for d in _rows12)):
    _summ12(f'np_eq_{_np}', [d for d in _rows12 if d['np_'] == _np])
# np=1 block: exact must equal ceiling (B ticket/route fixed given sealed status)
_np1 = [d for d in _rows12 if d['np_'] == 1]
if _np1:
    print(f"BLOCK1912 np1 configs={len(_np1)} episodes={sum(d['n_ep'] for d in _np1)} "
          f"max_abs_exact_minus_ceil={max(abs(d['pe']-d['ceil']) for d in _np1):.6f} "
          f"exact_values={sorted(set(str(d['exact']) for d in _np1))}")
print(f"CHECKS1912 anchors215_mean0.3517_max0.5115_max10ep_ceil0.7500=OK nb_le5_configs={len(_rows12)} nb_le5_episodes={len(_eps12)} "
      f"marginal_exact_vs_outcome_dist_maxdiff={_marg_maxdiff12:.2e} exact_le_ceil_all=OK max_exact_49_over_96=OK")
print("TRIALS1912 subset=nb<=5 configs of 215 success-conditioned sync anchors, exact enumeration (no new MC), MC inherited 10000 seeds/config, new_param_search=0, episodes non-independent (config-shared MC)")
print("NOTE1912 exact value is exact under ideal iid-word mask-rejection Fisher-Yates model of numpy Generator.shuffle; "
      "PCG64 low-bit independence and numpy-version implementation detail beyond MC agreement unverified; "
      "success-conditioned anchor sample, unconditional rate over all diverged rounds unverified; "
      "pend/pend same-ticket fill/exit assumed identical (unverified, as 1907); earn pubDate semantics unverified; censored 38 excluded; nb>5 configs not enumerated here (unverified exact values).")

# ================= 1917 tail: nb>5 configs p_sync MC / marginal-coupling ceiling ratio distribution (descriptive only) =================
# Definitions fixed before running. Group/configs = 1907/1912 group215 nonidentical earn pools, 37 MC configs
# (cfg97 = ordered A, ordered B, sealed flags of A; p_sync MC = 1897 estimate, 10000 seeds/config).
# Subset: configs with nb=|A|>5 (complement of 1912 nb<=5), all their episodes.
# Ceiling ceil_route (ceil07, 1907): sum_o min(P_base(o),P_earn(o)) over o=(route,ticket) marginals
# (_outcome_dist), an upper bound for ANY coupling incl common-seed shuffle; no-sealed case ceil=np/nb.
# Tightness ratio := p_sync_MC / ceil_route. gap := ceil_route - p_sync_MC. excess := p_sync_MC - ceil_route,
# judged vs MC se at ceiling se07=sqrt(ceil*(1-ceil)/10000), z07=excess/se07 (1907 fields, reused).
# ratio_mc_se := sqrt(p_sync_MC*(1-p_sync_MC)/10000)/ceil_route (delta-method scale of the MC ratio only).
# Exact p_sync for nb>5 is NOT enumerated here and remains unverified; ratio is an MC estimate of the
# true tightness, not the true value. Fixed descriptive ratio bins [0,.25,.5,.75,.9,1,inf) only.
# Summaries both config-weighted (each of the configs once) and episode-weighted (n_ep weights);
# episodes sharing a config share the MC estimate, so episode weighting is descriptive, not independent.
# Context line vs 1912 nb<=5 exact_over_ceil is labelled exact-vs-MC, not a like-for-like test.
# No new params, no threshold scan, no rule change, no split-half, no pass claim.
print("DEF1917 subset=nb>5 configs of 1907/1912 group215 (37 MC configs, p_sync MC 10000 seeds/config); "
      "ceil_route=sum_o min(P_base(o),P_earn(o)) marginal-coupling upper bound (1907 ceil07, no-sealed ceil=np/nb); "
      "ratio=p_sync_MC/ceil_route, gap=ceil_route-p_sync_MC, excess=p_sync_MC-ceil_route, "
      "z_vs_ceil=excess/sqrt(ceil*(1-ceil)/10000), ratio_mc_se=sqrt(p_mc*(1-p_mc)/10000)/ceil_route; "
      "exact p_sync for nb>5 NOT enumerated, unverified, ratio is MC estimate only; "
      "fixed descriptive ratio bins [0,.25,.5,.75,.9,1,inf); config- and episode-weighted summaries; "
      "descriptive only, no threshold scan, no split-half, no pass claim.")
# anchors from 1912 (must reproduce before any new number)
assert len(_g07) == 215 and round(float(_ps07.mean()), 4) == 0.3517 and round(float(_ps07.max()), 4) == 0.5115
assert len(_cfg12) == 19 and len(_eps12) == 126 and len(_cfg07) == 37
print(f"ANCHOR1917 group215_p_sync_mean={_ps07.mean():.4f} p_sync_max={_ps07.max():.4f} "
      f"configs_total={len(_cfg07)} nb_le5_configs={len(_cfg12)} nb_le5_episodes={len(_eps12)} (1912 anchors reproduced)")
_cfg17 = {k: v for k, v in _cfg07.items() if v[0]['nb'] > 5}
_eps17 = [r for r in _g07 if r['nb'] > 5]
assert len(_cfg17) == 18 and len(_eps17) == 89, (len(_cfg17), len(_eps17))
assert len(_cfg17) + len(_cfg12) == 37 and len(_eps17) + len(_eps12) == 215
print(f"SUBSET1917 nb_gt5_configs={len(_cfg17)}/37 nb_gt5_episodes={len(_eps17)}/215 "
      f"nb_exact=" + " ".join(f"{k}={v}" for k, v in sorted(_C02(r['nb'] for r in _eps17).items())) +
      f" configs_by_nb=" + " ".join(f"{k}={v}" for k, v in sorted(_C02(v[0]['nb'] for v in _cfg17.values()).items())) +
      f" np_exact=" + " ".join(f"{k}={v}" for k, v in sorted(_C02(r['np_'] for r in _eps17).items())) +
      f" size_diff_exact=" + " ".join(f"{k}={v}" for k, v in sorted(_C02(r['diff07'] for r in _eps17).items())) +
      f" episodes_with_sealed_any={sum(r['sealed_b']+r['sealed_p']>0 for r in _eps17)}")
_rows17 = []
for key, rs in _cfg17.items():
    r = rs[0]; A = list(r['A'])
    sealed = {x: bool(luS[r['t'], x]) for x in A}
    assert key[2] == tuple(sealed[x] for x in A)
    # all episodes of a config share nb/np/ceil/p_sync by construction; verify
    assert all(x['nb'] == r['nb'] and x['np_'] == r['np_'] and x['p_sync'] == r['p_sync']
               and abs(x['ceil07'] - r['ceil07']) < 1e-12 for x in rs)
    pmc = float(r['p_sync']); ceil = float(r['ceil07'])
    assert ceil > 0
    _rows17.append(dict(key=key, rs=rs, n_ep=len(rs), nb=r['nb'], np_=r['np_'], diff=r['diff07'],
                        rempos=list(r['rempos07']),
                        sealed_pos=[i for i, x in enumerate(A) if sealed[x]],
                        pmc=pmc, ceil=ceil, jac=float(r['jac07']),
                        ceil_minus_jac=ceil - float(r['jac07']),
                        ratio=pmc / ceil, gap=ceil - pmc, excess=pmc - ceil,
                        se_ceil=float(r['se07']), z=float(r['z07']),
                        ratio_se=float(np.sqrt(pmc * (1 - pmc) / S_MC97)) / ceil,
                        p_ind=float(r['p_ind'])))
_rows17.sort(key=lambda d: (d['nb'], d['np_'], d['rempos'], d['sealed_pos'], -d['n_ep']))
for ci, d in enumerate(_rows17, 1):
    d['cid'] = ci
    print(f"CFG1917 cid={ci} n_episodes={d['n_ep']} nb={d['nb']} np={d['np_']} size_diff={d['diff']} "
          f"removed_pos={d['rempos']} sealed_pos={d['sealed_pos']} p_mc={d['pmc']:.4f} ceil={d['ceil']:.4f} "
          f"jac_np_over_nb={d['jac']:.4f} ceil_minus_jac={d['ceil_minus_jac']:+.4f} ratio_mc_over_ceil={d['ratio']:.4f} "
          f"ratio_mc_se={d['ratio_se']:.4f} gap_ceil_minus_mc={d['gap']:.4f} excess_mc_minus_ceil={d['excess']:+.4f} "
          f"mc_se_at_ceil={d['se_ceil']:.4f} z_vs_ceil={d['z']:+.2f} p_ind={d['p_ind']:.4f}")
def _dist17(label, vals, weights=None):
    a = np.array(vals, float)
    if weights is None:
        print(f"DIST1917 {label} [{_q07(a)}]")
    else:
        w = np.array(weights, float); w = w / w.sum()
        # weighted quantiles via sorted cumulative weights (descriptive)
        o = np.argsort(a); aw = a[o]; cw = np.cumsum(w[o])
        q = lambda p: float(aw[min(int(np.searchsorted(cw, p)), len(aw) - 1)])
        print(f"DIST1917 {label} n_episodes={int(np.sum(weights))} mean={float(np.sum(w*a)):.4f} "
              f"min={a.min():.4f} p10={q(0.10):.4f} p25={q(0.25):.4f} med={q(0.50):.4f} "
              f"p75={q(0.75):.4f} p90={q(0.90):.4f} max={a.max():.4f}")
_dist17('ratio_config_weighted', [d['ratio'] for d in _rows17])
_dist17('ratio_episode_weighted', [d['ratio'] for d in _rows17], [d['n_ep'] for d in _rows17])
_dist17('p_mc_config_weighted', [d['pmc'] for d in _rows17])
_dist17('p_mc_episode_weighted', [d['pmc'] for d in _rows17], [d['n_ep'] for d in _rows17])
_dist17('ceil_config_weighted', [d['ceil'] for d in _rows17])
_dist17('ceil_episode_weighted', [d['ceil'] for d in _rows17], [d['n_ep'] for d in _rows17])
_dist17('gap_config_weighted', [d['gap'] for d in _rows17])
_dist17('gap_episode_weighted', [d['gap'] for d in _rows17], [d['n_ep'] for d in _rows17])
def _summ17(label, ds):
    if not ds:
        print(f"SUMM1917 {label} configs=0 episodes=0"); return
    nep = sum(d['n_ep'] for d in ds)
    we = lambda f: sum(d['n_ep'] * f(d) for d in ds) / nep
    ce = lambda f: float(np.mean([f(d) for d in ds]))
    ratios = np.array([d['ratio'] for d in ds])
    print(f"SUMM1917 {label} configs={len(ds)} episodes={nep} "
          f"ratio_mean_epw={we(lambda d: d['ratio']):.4f} ratio_mean_cfgw={ce(lambda d: d['ratio']):.4f} "
          f"ratio_med_cfgw={float(np.median(ratios)):.4f} ratio_min={ratios.min():.4f} ratio_max={ratios.max():.4f} "
          f"p_mc_mean_epw={we(lambda d: d['pmc']):.4f} p_mc_mean_cfgw={ce(lambda d: d['pmc']):.4f} "
          f"ceil_mean_epw={we(lambda d: d['ceil']):.4f} ceil_mean_cfgw={ce(lambda d: d['ceil']):.4f} "
          f"gap_mean_epw={we(lambda d: d['gap']):.4f} gap_mean_cfgw={ce(lambda d: d['gap']):.4f} "
          f"ratio_gt_1_configs={int((ratios > 1).sum())} max_excess={max(d['excess'] for d in ds):+.4f} "
          f"max_z_vs_ceil={max(d['z'] for d in ds):+.2f}")
_summ17('nb_gt5_all', _rows17)
for _nb in sorted(set(d['nb'] for d in _rows17)):
    _summ17(f'nb_eq_{_nb}', [d for d in _rows17 if d['nb'] == _nb])
for _np in sorted(set(d['np_'] for d in _rows17)):
    _summ17(f'np_eq_{_np}', [d for d in _rows17 if d['np_'] == _np])
for _df in sorted(set(d['diff'] for d in _rows17)):
    _summ17(f'size_diff_eq_{_df}', [d for d in _rows17 if d['diff'] == _df])
_summ17('np_eq_1_block', [d for d in _rows17 if d['np_'] == 1])
_summ17('np_gt_1_block', [d for d in _rows17 if d['np_'] > 1])
_summ17('sealed_pos_nonempty', [d for d in _rows17 if d['sealed_pos']])
_summ17('sealed_pos_empty', [d for d in _rows17 if not d['sealed_pos']])
# fixed descriptive ratio bins
_bins17 = [(0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 0.9), (0.9, 1.0), (1.0, float('inf'))]
for _lo, _hi in _bins17:
    _ds = [d for d in _rows17 if _lo <= d['ratio'] < _hi]
    _lab = f"[{_lo:.2f},{_hi:.2f})" if _hi != float('inf') else f"[{_lo:.2f},inf)"
    print(f"RATIOBIN1917 ratio{_lab} configs={len(_ds)}({len(_ds)/len(_rows17):.4f}) "
          f"episodes={sum(d['n_ep'] for d in _ds)}({sum(d['n_ep'] for d in _ds)/len(_eps17):.4f}) "
          f"cids={[d['cid'] for d in _ds]}")
# extremes
_dmaxr = max(_rows17, key=lambda d: d['ratio']); _dminr = min(_rows17, key=lambda d: d['ratio'])
_dmaxp = max(_rows17, key=lambda d: d['pmc'])
for _tag, d in (('ratio_max', _dmaxr), ('ratio_min', _dminr), ('p_mc_max', _dmaxp)):
    print(f"EXTREME1917 {_tag} cid={d['cid']} n_episodes={d['n_ep']} nb={d['nb']} np={d['np_']} size_diff={d['diff']} "
          f"removed_pos={d['rempos']} sealed_pos={d['sealed_pos']} p_mc={d['pmc']:.4f} ceil={d['ceil']:.4f} "
          f"ratio={d['ratio']:.4f} ratio_mc_se={d['ratio_se']:.4f} gap={d['gap']:.4f} z_vs_ceil={d['z']:+.2f}")
# correlations, config level (n=18) and episode level (n=89, non-independent), descriptive only
for _level, _ds, _w in (('config', _rows17, None),):
    _y = np.array([d['ratio'] for d in _ds], float)
    for _name, _f in (('nb', lambda d: d['nb']), ('np', lambda d: d['np_']),
                      ('size_diff', lambda d: d['diff']), ('ceil', lambda d: d['ceil']),
                      ('jac', lambda d: d['jac']), ('p_mc', lambda d: d['pmc'])):
        _x = np.array([_f(d) for d in _ds], float)
        if len(set(_x.tolist())) < 2:
            print(f"CORR1917 ratio_vs_{_name}_{_level} n={len(_ds)} x_constant={_x[0]:.4f} pearson=undefined spearman=undefined")
        else:
            print(f"CORR1917 ratio_vs_{_name}_{_level} n={len(_ds)} pearson={np.corrcoef(_x,_y)[0,1]:.4f} "
                  f"spearman={stats.spearmanr(_x,_y).statistic:.4f}")
# context vs 1912 nb<=5 exact tightness (exact vs MC, labelled, not like-for-like)
_r12 = np.array([d['pe'] / d['ceil'] for d in _rows12], float)
_r12mc = np.array([d['pmc'] / d['ceil'] for d in _rows12], float)
_r17 = np.array([d['ratio'] for d in _rows17], float)
_w12 = np.array([d['n_ep'] for d in _rows12], float); _w17 = np.array([d['n_ep'] for d in _rows17], float)
print(f"CONTEXT1917 nb_le5_exact_over_ceil_configw_mean={_r12.mean():.4f} med={np.median(_r12):.4f} "
      f"min={_r12.min():.4f} max={_r12.max():.4f} episodew_mean={float(np.sum(_w12*_r12)/_w12.sum()):.4f} configs={len(_rows12)} episodes={int(_w12.sum())} | "
      f"nb_le5_mc_over_ceil_configw_mean={_r12mc.mean():.4f} med={np.median(_r12mc):.4f} episodew_mean={float(np.sum(_w12*_r12mc)/_w12.sum()):.4f} | "
      f"nb_gt5_mc_over_ceil_configw_mean={_r17.mean():.4f} med={np.median(_r17):.4f} min={_r17.min():.4f} max={_r17.max():.4f} "
      f"episodew_mean={float(np.sum(_w17*_r17)/_w17.sum()):.4f} configs={len(_rows17)} episodes={int(_w17.sum())} "
      f"(nb>5 exact unverified; comparison descriptive only)")
print(f"CHECKS1917 anchors215_mean0.3517_max0.5115=OK nb_gt5_configs={len(_rows17)} nb_gt5_episodes={len(_eps17)} "
      f"complement_of_1912_19cfg126ep=OK ceil_positive_all=OK config_fields_constant_within_config=OK "
      f"ratio_gt_1_configs={int((_r17 > 1).sum())} max_excess={max(d['excess'] for d in _rows17):+.4f} "
      f"max_z_vs_ceil={max(d['z'] for d in _rows17):+.2f}")
print("TRIALS1917 subset=nb>5 configs of 215 success-conditioned sync anchors, MC inherited 10000 seeds/config (no new MC, no exact enumeration), new_param_search=0, episodes non-independent (config-shared MC)")
print("NOTE1917 exact p_sync for nb>5 configs unverified (not enumerated here); ratio/gap are MC estimates with ratio_mc_se scale, "
      "true tightness may differ by MC noise and ratio>1 can only be MC noise above the marginal-coupling ceiling; "
      "success-conditioned anchor sample, unconditional rate over all diverged rounds unverified; "
      "pend/pend same-ticket fill/exit assumed identical (unverified, as 1907/1912); earn pubDate semantics unverified; censored 38 excluded.")

# ================= 1922 tail: composition of 1917 np=1 near-ceiling config, episode-level p_sync/gap vs np>1 (descriptive only) =================
# Definitions fixed before running. Target = the sole np=1 config among 1917 nb>5 configs (_rows17 cid=1,
# nb=6, removed_pos=[0,1,2,4,5], sealed_pos=[], ratio_mc_over_ceil=0.9720). Episode-level: list every episode
# sharing that config (ep/seed/term/anchor_day/dur/route/draw_gap/sealed counts/retained B position in A),
# each with the config-shared p_sync MC, ceil_route, gap=ceil-p_mc, ratio=p_mc/ceil (identical across its
# episodes by construction, verified). Contrast = np>1 block of same nb>5 set (17 configs/84 episodes):
# config- and episode-weighted ratio/p_mc/ceil/gap, ratio range, nearest (max-ratio) np>1 config, and
# episode-level distributions. Exact p_sync NOT enumerated here, unverified; gap/ratio are MC estimates only.
# No new params, no threshold scan, no rule change, no split-half, no pass claim.
print("DEF1922 target=sole np=1 config in 1917 nb>5 set (_rows17); episode-level listing of its episodes with "
      "config-shared p_sync_MC/ceil_route/gap=ceil-p_mc/ratio=p_mc/ceil; contrast=np>1 configs/episodes in same "
      "nb>5 set, config- and episode-weighted; exact p_sync NOT enumerated, unverified, MC estimate only; "
      "descriptive only, no threshold scan, no split-half, no pass claim.")
assert len(_rows17)==18 and len(_eps17)==89
_np1_22=[d for d in _rows17 if d['np_']==1]; _npgt_22=[d for d in _rows17 if d['np_']>1]
assert len(_np1_22)==1 and len(_npgt_22)==17
_d22=_np1_22[0]
assert _d22['cid']==1 and _d22['nb']==6 and _d22['n_ep']==5 and _d22['rempos']==[0,1,2,4,5] and _d22['sealed_pos']==[]
assert round(_d22['ratio'],4)==0.9720 and round(_d22['pmc'],4)==0.1620 and round(_d22['ceil'],4)==0.1667 and round(_d22['gap'],4)==0.0047
print(f"ANCHOR1922 nb_gt5_configs=18 nb_gt5_episodes=89 np1_configs=1 np1_episodes={_d22['n_ep']} np_gt1_configs=17 np_gt1_episodes={sum(d['n_ep'] for d in _npgt_22)} "
      f"target_cid={_d22['cid']} nb={_d22['nb']} np={_d22['np_']} removed_pos={_d22['rempos']} sealed_pos={_d22['sealed_pos']} "
      f"p_mc={_d22['pmc']:.4f} ceil={_d22['ceil']:.4f} ratio={_d22['ratio']:.4f} gap={_d22['gap']:.4f} (1917 anchors reproduced)")
_rs22=sorted(_d22['rs'],key=lambda r:(r['t'],r['seed'],r['ep']))
# composition checks: B is single retained ticket at A position 3, no sealed in A/B at anchor/draw
for r in _rs22:
    assert len(r['B'])==1 and r['A'].index(r['B'][0])==3 and r['nb']==6 and r['np_']==1
    assert r['p_sync']==_d22['pmc'] and abs(r['ceil07']-_d22['ceil'])<1e-12
print(f"COMPOSE1922 retained_pos_in_A=[3] removed_pos={_d22['rempos']} size_diff={_d22['diff']} sealed_pos={_d22['sealed_pos']} "
      f"seeds={sorted(set(r['seed'] for r in _rs22))} n_seeds={len(set(r['seed'] for r in _rs22))} "
      f"terms={dict(sorted(_C02(r['term'] for r in _rs22).items()))} "
      f"anchor_days={[str(days[r['t']]) for r in _rs22]} "
      f"dur_values={[r['dur'] for r in _rs22]} dur_med={np.median([r['dur'] for r in _rs22]):.1f} "
      f"routes={dict(sorted(_C02((r['route_b'],r['route_p']) for r in _rs22).items()))} "
      f"draw_gaps={sorted(set(r['draw_gap'] for r in _rs22))} sealed_b_values={sorted(set(r['sealed_b'] for r in _rs22))} sealed_p_values={sorted(set(r['sealed_p'] for r in _rs22))} "
      f"distinct_A_pools={len(set(tuple(r['A']) for r in _rs22))} distinct_B_tickets={len(set(r['B'][0] for r in _rs22))}")
for i,r in enumerate(_rs22,1):
    print(f"EP1922 idx={i} ep={r['ep']} seed={r['seed']} term={r['term']} anchor_day={days[r['t']]} dur={r['dur']} "
          f"route={r['route_b']}/{r['route_p']} draw_gap={r['draw_gap']} nb={r['nb']} np={r['np_']} retained_pos=3 removed_pos={r['rempos07']} "
          f"sealed_b={r['sealed_b']} sealed_p={r['sealed_p']} p_sync_mc={r['p_sync']:.4f} ceil={r['ceil07']:.4f} "
          f"gap_ceil_minus_mc={r['ceil07']-r['p_sync']:.4f} ratio_mc_over_ceil={r['p_sync']/r['ceil07']:.4f} "
          f"excess_mc_minus_ceil={r['p_sync']-r['ceil07']:+.4f} z_vs_ceil={r['z07']:+.2f} p_ind={r['p_ind']:.4f} p_common_mc={r['p_common']:.4f}")
def _summ22(label,ds):
    nep=sum(d['n_ep'] for d in ds)
    we=lambda f: sum(d['n_ep']*f(d) for d in ds)/nep
    ce=lambda f: float(np.mean([f(d) for d in ds]))
    ratios=np.array([d['ratio'] for d in ds]); gaps=np.array([d['gap'] for d in ds])
    print(f"SUMM1922 {label} configs={len(ds)} episodes={nep} ratio_mean_cfgw={ce(lambda d:d['ratio']):.4f} ratio_mean_epw={we(lambda d:d['ratio']):.4f} "
          f"ratio_med_cfgw={float(np.median(ratios)):.4f} ratio_min={ratios.min():.4f} ratio_max={ratios.max():.4f} "
          f"p_mc_mean_cfgw={ce(lambda d:d['pmc']):.4f} p_mc_mean_epw={we(lambda d:d['pmc']):.4f} "
          f"ceil_mean_cfgw={ce(lambda d:d['ceil']):.4f} ceil_mean_epw={we(lambda d:d['ceil']):.4f} "
          f"gap_mean_cfgw={ce(lambda d:d['gap']):.4f} gap_mean_epw={we(lambda d:d['gap']):.4f} gap_min={gaps.min():.4f} gap_max={gaps.max():.4f} "
          f"nb_mean_epw={we(lambda d:d['nb']):.4f} np_mean_epw={we(lambda d:d['np_']):.4f} size_diff_mean_epw={we(lambda d:d['diff']):.4f} "
          f"max_z_vs_ceil={max(d['z'] for d in ds):+.2f}")
_summ22('np_eq_1_target',_np1_22); _summ22('np_gt_1_contrast',_npgt_22); _summ22('nb_gt5_all',_rows17)
# episode-level distributions (episodes share config MC; non-independent, descriptive)
for _lab,_ds in [('np_eq_1',_np1_22),('np_gt_1',_npgt_22)]:
    _eps=[r for d in _ds for r in d['rs']]
    print(f"EPDIST1922 {_lab} episodes={len(_eps)} p_sync[{_q07([r['p_sync'] for r in _eps])}] ceil[{_q07([r['ceil07'] for r in _eps])}] "
          f"gap[{_q07([r['ceil07']-r['p_sync'] for r in _eps])}] ratio[{_q07([r['p_sync']/r['ceil07'] for r in _eps])}] "
          f"dur_med={np.median([r['dur'] for r in _eps]):.1f} seeds_present={len(set(r['seed'] for r in _eps))} "
          f"terms={dict(sorted(_C02(r['term'] for r in _eps).items()))}")
_near22=max(_npgt_22,key=lambda d:d['ratio']); _far22=min(_npgt_22,key=lambda d:d['ratio'])
for _tag,d in [('np_gt1_ratio_max_nearest',_near22),('np_gt1_ratio_min',_far22)]:
    print(f"EXTREME1922 {_tag} cid={d['cid']} n_episodes={d['n_ep']} nb={d['nb']} np={d['np_']} size_diff={d['diff']} removed_pos={d['rempos']} "
          f"sealed_pos={d['sealed_pos']} p_mc={d['pmc']:.4f} ceil={d['ceil']:.4f} ratio={d['ratio']:.4f} gap={d['gap']:.4f} z_vs_ceil={d['z']:+.2f}")
print(f"DIFF1922 target_minus_np_gt1 ratio_vs_cfgw_mean={_d22['ratio']-float(np.mean([d['ratio'] for d in _npgt_22])):+.4f} "
      f"ratio_vs_epw_mean={_d22['ratio']-sum(d['n_ep']*d['ratio'] for d in _npgt_22)/84:+.4f} ratio_vs_np_gt1_max={_d22['ratio']-_near22['ratio']:+.4f} "
      f"gap_vs_cfgw_mean={_d22['gap']-float(np.mean([d['gap'] for d in _npgt_22])):+.4f} gap_vs_epw_mean={_d22['gap']-sum(d['n_ep']*d['gap'] for d in _npgt_22)/84:+.4f} "
      f"gap_vs_np_gt1_min_gap={_d22['gap']-min(d['gap'] for d in _npgt_22):+.4f} ceil_vs_epw_mean={_d22['ceil']-sum(d['n_ep']*d['ceil'] for d in _npgt_22)/84:+.4f} "
      f"p_mc_vs_epw_mean={_d22['pmc']-sum(d['n_ep']*d['pmc'] for d in _npgt_22)/84:+.4f}")
print(f"SHARE1922 target_episodes_share_nb_gt5={_d22['n_ep']}/89={_d22['n_ep']/89:.4f} target_configs_share=1/18={1/18:.4f} "
      f"target_share_of_215={_d22['n_ep']/215:.4f} sum_gap_target_episodes={_d22['n_ep']*_d22['gap']:.4f} sum_gap_np_gt1_episodes={sum(d['n_ep']*d['gap'] for d in _npgt_22):.4f}")
print("CHECKS1922 anchors1917_cid1_ratio0.9720_p0.1620_ceil0.1667_gap0.0047=OK np1_configs1_episodes5 np_gt1_configs17_episodes84=OK "
      "episode_fields_constant_within_target_config=OK retained_pos3_all5=OK")
print("TRIALS1922 subset=np=1 target config (5 episodes) vs np>1 (17 configs/84 episodes) within 1917 nb>5 set, MC inherited 10000 seeds/config (no new MC, no exact enumeration), new_param_search=0, episodes non-independent (config-shared MC)")
print("NOTE1922 exact p_sync for this nb=6/np=1 config unverified (not enumerated here); episode p_sync/gap/ratio are the single config-shared MC estimate repeated over its 5 episodes, not 5 independent estimates; "
      "success-conditioned anchor sample, unconditional rate unverified; pend/pend same-ticket fill/exit assumed identical (unverified, as 1907/1912/1917); earn pubDate semantics unverified; censored 38 excluded.")

# ================= 1927 tail: same-anchor same-pool episode dedup and its effect on p_sync config stats (descriptive only) =================
# Definitions fixed before running. Dedup key K=(anchor day t, ordered A pool, ordered B pool); keep exactly
# one episode per K (lowest seed, then lowest ep; representative choice cannot affect p_sync/ceil/nb/np,
# verified constant within K and K maps to a single cfg97 config). Scopes inherited, not scanned:
# all group215 (37 configs), nb>5 subset of 1917/1922 (18 configs/89 episodes), nb<=5 complement of 1912
# (19 configs/126 episodes), and the 1922 target np=1 config. Before/after compared on: episode/config
# counts, duplicates removed, episodes-per-config, episode-weighted and config-weighted p_sync/ceil/
# gap=ceil-p_mc/ratio=p_mc/ceil (mean/med/p10/p90/min/max), sum_p_sync, MC SE of the episode-weighted
# mean (config-shared MC, 10000 seeds/config), effective config count 1/sum(w_cfg^2), target weight.
# Exact p_sync NOT enumerated here (nb>5 exact unverified); all values are inherited MC estimates.
# No new params, no threshold scan, no rule change, no split-half, no pass claim.
print("DEF1927 dedup_key=(anchor_day_t,ordered_A_pool,ordered_B_pool) keep_one_per_key(lowest seed,ep); "
      "scopes=all215(37cfg)/nb_gt5_1917(18cfg,89ep)/nb_le5_1912(19cfg,126ep)/1922_target_np1; "
      "before_vs_after episode-weighted and config-weighted p_sync_MC/ceil/gap/ratio; exact p_sync NOT "
      "enumerated, unverified (nb>5), MC estimate only; descriptive only, no threshold scan, no split-half, no pass claim.")
assert len(_g07)==215 and len(_cfg07)==37 and len(_eps17)==89 and len(_rows17)==18
assert len(_eps12)==126 and len(_rows12)==19
def _dedup27(rs):
    groups={}
    for r in rs: groups.setdefault((r['t'],tuple(r['A']),tuple(r['B'])),[]).append(r)
    kept=[]; removed=[]
    for k,g in groups.items():
        assert len(set(x['cfg97'] for x in g))==1
        assert len(set(x['p_sync'] for x in g))==1 and len(set(round(x['ceil07'],12) for x in g))==1
        assert len(set((x['nb'],x['np_']) for x in g))==1
        g=sorted(g,key=lambda x:(x['seed'],x['ep']))
        kept.append(g[0]); removed.extend(g[1:])
    return groups,kept,removed
def _stats27(label,rs):
    # rs = episode list; config stats from distinct cfg97 in rs (one row per config)
    cfgs={}
    for r in rs: cfgs.setdefault(r['cfg97'],[]).append(r)
    def q(vals):
        a=np.array(vals,float)
        return (f"mean={a.mean():.4f} med={np.median(a):.4f} p10={np.percentile(a,10):.4f} "
                f"p90={np.percentile(a,90):.4f} min={a.min():.4f} max={a.max():.4f}")
    ep_p=[r['p_sync'] for r in rs]; ep_c=[r['ceil07'] for r in rs]
    ep_g=[r['ceil07']-r['p_sync'] for r in rs]; ep_r=[r['p_sync']/r['ceil07'] for r in rs]
    cg=[v[0] for v in cfgs.values()]
    cg_p=[r['p_sync'] for r in cg]; cg_c=[r['ceil07'] for r in cg]
    cg_g=[r['ceil07']-r['p_sync'] for r in cg]; cg_r=[r['p_sync']/r['ceil07'] for r in cg]
    n=len(rs)
    mcse=float(np.sqrt(sum((len(v)/n)**2*v[0]['p_sync']*(1-v[0]['p_sync'])/S_MC97 for v in cfgs.values())))
    eff=1.0/sum((len(v)/n)**2 for v in cfgs.values())
    epc=[len(v) for v in cfgs.values()]
    print(f"STAT1927 {label} episodes={n} configs={len(cfgs)} anchor_days={len(set(r['t'] for r in rs))} "
          f"ep_per_cfg[min={min(epc)} med={np.median(epc):.1f} max={max(epc)}] eff_configs={eff:.4f} "
          f"sum_p_sync={sum(ep_p):.4f} epw_mean_mc_se={mcse:.4f}")
    print(f"EPW1927 {label} p_sync[{q(ep_p)}] ceil[{q(ep_c)}] gap[{q(ep_g)}] ratio[{q(ep_r)}]")
    print(f"CFGW1927 {label} p_sync[{q(cg_p)}] ceil[{q(cg_c)}] gap[{q(cg_g)}] ratio[{q(cg_r)}]")
    return dict(n=n,ncfg=len(cfgs),ep_p_mean=float(np.mean(ep_p)),ep_c_mean=float(np.mean(ep_c)),
                ep_g_mean=float(np.mean(ep_g)),ep_r_mean=float(np.mean(ep_r)),
                ep_p_med=float(np.median(ep_p)),ep_r_med=float(np.median(ep_r)),
                cg_p_mean=float(np.mean(cg_p)),cg_r_mean=float(np.mean(cg_r)),
                cg_g_mean=float(np.mean(cg_g)),cg_c_mean=float(np.mean(cg_c)),
                sum_p=float(sum(ep_p)),mcse=mcse,eff=eff)
_scopes27=[('all215',_g07),('nb_gt5',_eps17),('nb_le5',_eps12)]
_res27={}
for _lab,_rs in _scopes27:
    _groups,_kept,_removed=_dedup27(_rs)
    _sizes=sorted((len(g) for g in _groups.values()),reverse=True)
    _dup=[g for g in _groups.values() if len(g)>1]
    print(f"DEDUP1927 {_lab} episodes_before={len(_rs)} dedup_keys={len(_groups)} episodes_after={len(_kept)} "
          f"removed={len(_removed)}({len(_removed)/len(_rs):.4f}) dup_groups={len(_dup)} "
          f"episodes_in_dup_groups={sum(len(g) for g in _dup)}({sum(len(g) for g in _dup)/len(_rs):.4f}) "
          f"group_size_dist={dict(sorted(_C02(_sizes).items()))} max_group={max(_sizes)} "
          f"anchor_days_before={len(set(r['t'] for r in _rs))} anchor_days_after={len(set(r['t'] for r in _kept))}")
    if _dup:
        print(f"DUPCOMP1927 {_lab} dup_groups_seeds_all_distinct={sum(len(set(x['seed'] for x in g))==len(g) for g in _dup)}/{len(_dup)} "
              f"dup_groups_term_heterogeneous={sum(len(set(x['term'] for x in g))>1 for g in _dup)}/{len(_dup)} "
              f"dup_groups_dur_heterogeneous={sum(len(set(x['dur'] for x in g))>1 for g in _dup)}/{len(_dup)} "
              f"dup_groups_route_heterogeneous={sum(len(set((x['route_b'],x['route_p']) for x in g))>1 for g in _dup)}/{len(_dup)} "
              f"removed_terms={dict(sorted(_C02(r['term'] for r in _removed).items()))} "
              f"removed_anchor_years={dict(sorted(_C02(days[r['t']][:4] for r in _removed).items()))}")
    _b=_stats27(_lab+'_before',_rs); _a=_stats27(_lab+'_after_dedup',_kept)
    print(f"DELTA1927 {_lab} episodes {_b['n']}->{_a['n']} configs {_b['ncfg']}->{_a['ncfg']} "
          f"epw_p_mean {_b['ep_p_mean']:.4f}->{_a['ep_p_mean']:.4f}({ _a['ep_p_mean']-_b['ep_p_mean']:+.4f}) "
          f"epw_p_med {_b['ep_p_med']:.4f}->{_a['ep_p_med']:.4f}({ _a['ep_p_med']-_b['ep_p_med']:+.4f}) "
          f"epw_ceil_mean {_b['ep_c_mean']:.4f}->{_a['ep_c_mean']:.4f}({ _a['ep_c_mean']-_b['ep_c_mean']:+.4f}) "
          f"epw_gap_mean {_b['ep_g_mean']:.4f}->{_a['ep_g_mean']:.4f}({ _a['ep_g_mean']-_b['ep_g_mean']:+.4f}) "
          f"epw_ratio_mean {_b['ep_r_mean']:.4f}->{_a['ep_r_mean']:.4f}({ _a['ep_r_mean']-_b['ep_r_mean']:+.4f}) "
          f"epw_ratio_med {_b['ep_r_med']:.4f}->{_a['ep_r_med']:.4f}({ _a['ep_r_med']-_b['ep_r_med']:+.4f}) "
          f"cfgw_p_mean {_b['cg_p_mean']:.4f}->{_a['cg_p_mean']:.4f}({ _a['cg_p_mean']-_b['cg_p_mean']:+.4f}) "
          f"cfgw_ratio_mean {_b['cg_r_mean']:.4f}->{_a['cg_r_mean']:.4f}({ _a['cg_r_mean']-_b['cg_r_mean']:+.4f}) "
          f"sum_p_sync {_b['sum_p']:.4f}->{_a['sum_p']:.4f} epw_mc_se {_b['mcse']:.4f}->{_a['mcse']:.4f} "
          f"eff_configs {_b['eff']:.4f}->{_a['eff']:.4f}")
    _res27[_lab]=(_groups,_kept,_removed,_b,_a)
# per-config multiplicity before/after, all 37 configs sorted by removed desc then nb/np
_cfgmult27=[]
for _key,_rs in _cfg07.items():
    _g,_k,_rm=_dedup27(_rs); r=_rs[0]
    _cfgmult27.append((len(_rm),len(_rs),len(_k),len(set(x['t'] for x in _rs)),r))
_cfgmult27.sort(key=lambda z:(-z[0],z[4]['nb'],z[4]['np_'],-z[1]))
for _rmn,_nb4,_naft,_nanch,r in _cfgmult27:
    print(f"CFGMULT1927 nb={r['nb']} np={r['np_']} removed_pos={r['rempos07']} p_sync_mc={r['p_sync']:.4f} "
          f"ceil={r['ceil07']:.4f} ratio={r['p_sync']/r['ceil07']:.4f} episodes_before={_nb4} after_dedup={_naft} "
          f"removed={_rmn} distinct_anchor_days={_nanch}")
print(f"ANCHSPAN1927 configs_spanning_gt1_anchor={sum(1 for z in _cfgmult27 if z[3]>1)}/37 "
      f"episodes_in_such_configs={sum(z[1] for z in _cfgmult27 if z[3]>1)}/215 "
      f"distinct_anchors_per_config_dist={dict(sorted(_C02(z[3] for z in _cfgmult27).items()))} "
      f"configs_with_removed_gt0={sum(1 for z in _cfgmult27 if z[0]>0)}/37")
# 1922 target weight before/after
_tgt27=[r for r in _g07 if r['cfg97']==_d22['key']]
assert len(_tgt27)==5
for _lab in ('all215','nb_gt5'):
    _groups,_kept,_removed,_b,_a=_res27[_lab]
    _tkept=[r for r in _kept if r['cfg97']==_d22['key']]
    print(f"TARGET1927 scope={_lab} target_episodes 5->{len(_tkept)} target_share_episodes "
          f"{5/_b['n']:.4f}->{len(_tkept)/_a['n']:.4f} target_share_configs {1/_b['ncfg']:.4f}->{1/_a['ncfg']:.4f} "
          f"target_p_sync_mc={_d22['pmc']:.4f} ceil={_d22['ceil']:.4f} ratio={_d22['ratio']:.4f} "
          f"target_contrib_to_epw_p_mean {5*_d22['pmc']/_b['n']:.4f}->{len(_tkept)*_d22['pmc']/_a['n']:.4f}")
# anchor-year counts before/after (all215)
for _lab,_rs in (('before',_g07),('after_dedup',_res27['all215'][1])):
    print(f"YEAR1927 all215_{_lab} anchor_year_counts={dict(sorted(_C02(days[r['t']][:4] for r in _rs).items()))} total={len(_rs)}")
assert _res27['all215'][3]['ncfg']==_res27['all215'][4]['ncfg']==37
assert _res27['nb_gt5'][3]['ncfg']==_res27['nb_gt5'][4]['ncfg']==18
assert _res27['nb_le5'][3]['ncfg']==_res27['nb_le5'][4]['ncfg']==19
print("CHECKS1927 anchors215_37cfg_nbgt5_89ep18cfg_nble5_126ep19cfg=OK target1922_5ep_ratio0.9720=OK "
      "dedup_key_single_cfg97_and_constant_p_ceil_nb_np=OK config_count_unchanged_all_scopes=OK")
print("TRIALS1927 dedup of 215 success-conditioned sync anchors (37 configs), MC inherited 10000 seeds/config "
      "(no new MC, no exact enumeration), new_param_search=0, retained set is one episode per config; "
      "cross-config independence not claimed)")
print("NOTE1927 exact p_sync for nb>5 configs unverified (not enumerated here); dedup changes episode weights only, "
      "config-weighted stats unchanged by construction when no config is eliminated; representative kept per key "
      "is arbitrary for p_sync; term/route homogeneous within dup groups but dur may differ (see DUPCOMP1927); "
      "success-conditioned anchor sample, unconditional rate unverified; pend/pend same-ticket fill/exit assumed "
      "identical (unverified, as 1907/1912/1917/1922); earn pubDate semantics unverified; censored 38 excluded.")

# ================= 1932 tail: deduped 37-config p_sync distribution: ratio distribution and nb strata (descriptive only) =================
# Definitions fixed before running. Sample = 1927 deduped set (one episode per same-anchor same-pool key,
# = 37 configs, config-equal weight). ratio=p_sync_mc/ceil, gap=ceil-p_sync_mc. Ratio histogram uses fixed
# 0.2-width bins [0,0.2),[0.2,0.4),[0.4,0.6),[0.6,0.8),[0.8,1.0),[1.0,inf). nb strata: each exact nb value,
# fixed bands nb=2-3/4-5/6-7/8+, and inherited nb<=5 vs nb>5 split (1912/1917). np=1 vs np>1 cross shown only
# as composition context. Spearman correlations descriptive. Exact p_sync NOT enumerated, unverified (nb>5);
# all values inherited MC estimates (10000 seeds/config). No new params, no threshold scan for selection,
# no rule change, no split-half, no pass claim.
print("DEF1932 sample=1927_deduped_37configs(config_equal_weight) ratio=p_sync_mc/ceil gap=ceil-p_sync_mc "
      "ratio_hist_fixed_bins=[0,0.2,0.4,0.6,0.8,1.0,inf) nb_strata=exact_nb+fixed_bands(2-3/4-5/6-7/8plus)+inherited(nb_le5/nb_gt5) "
      "exact p_sync NOT enumerated, unverified (nb>5), MC estimate only; descriptive only, no threshold scan, no split-half, no pass claim.")
_kept32=_res27['all215'][1]
assert len(_kept32)==37 and len(set(r['cfg97'] for r in _kept32))==37
_rows32=[]
for r in _kept32:
    _rows32.append(dict(nb=r['nb'],np_=r['np_'],p=r['p_sync'],ceil=r['ceil07'],
                        gap=r['ceil07']-r['p_sync'],ratio=r['p_sync']/r['ceil07'],t=r['t']))
def _q32(vals):
    a=np.array(vals,float)
    return (f"n={len(a)} mean={a.mean():.4f} sd={a.std(ddof=1) if len(a)>1 else 0:.4f} "
            f"p0={a.min():.4f} p10={np.percentile(a,10):.4f} p25={np.percentile(a,25):.4f} "
            f"med={np.median(a):.4f} p75={np.percentile(a,75):.4f} p90={np.percentile(a,90):.4f} p100={a.max():.4f} "
            f"IQR={np.percentile(a,75)-np.percentile(a,25):.4f}")
for _nm in ('ratio','p','ceil','gap'):
    print(f"DIST1932 all37 {_nm}[{_q32([x[_nm] for x in _rows32])}]")
_bins32=[(0.0,0.2),(0.2,0.4),(0.4,0.6),(0.6,0.8),(0.8,1.0),(1.0,float('inf'))]
for _lo,_hi in _bins32:
    _sel=[x for x in _rows32 if _lo<=x['ratio']<_hi]
    _lab=f"[{_lo:.1f},{_hi:.1f})" if _hi!=float('inf') else "[1.0,inf)"
    print(f"HIST1932 ratio_bin={_lab} count={len(_sel)} share={len(_sel)/37:.4f} "
          f"nb_values={sorted(x['nb'] for x in _sel)} np1_count={sum(x['np_']==1 for x in _sel)}")
for _thr in (0.4,0.6,0.8,0.95,1.0):
    print(f"TAIL1932 ratio_ge_{_thr:.2f} count={sum(x['ratio']>=_thr for x in _rows32)} share={sum(x['ratio']>=_thr for x in _rows32)/37:.4f} "
          f"ratio_lt_{_thr:.2f} count={sum(x['ratio']<_thr for x in _rows32)}")
def _stratum32(label,sel):
    if not sel:
        print(f"NB1932 {label} n=0"); return
    print(f"NB1932 {label} n={len(sel)} share={len(sel)/37:.4f} np1={sum(x['np_']==1 for x in sel)} "
          f"ratio[{_q32([x['ratio'] for x in sel])}] p_mean={np.mean([x['p'] for x in sel]):.4f} p_med={np.median([x['p'] for x in sel]):.4f} "
          f"ceil_mean={np.mean([x['ceil'] for x in sel]):.4f} gap_mean={np.mean([x['gap'] for x in sel]):.4f}")
for _nb in sorted(set(x['nb'] for x in _rows32)):
    _stratum32(f"nb_eq_{_nb}",[x for x in _rows32 if x['nb']==_nb])
for _lab,_lo,_hi in [('nb_2_3',2,3),('nb_4_5',4,5),('nb_6_7',6,7),('nb_8plus',8,10**9)]:
    _stratum32(_lab,[x for x in _rows32 if _lo<=x['nb']<=_hi])
_stratum32('nb_le5_inherited',[x for x in _rows32 if x['nb']<=5])
_stratum32('nb_gt5_inherited',[x for x in _rows32 if x['nb']>5])
_stratum32('np_eq_1',[x for x in _rows32 if x['np_']==1])
_stratum32('np_gt_1',[x for x in _rows32 if x['np_']>1])
for _lab,_lo,_hi in [('nb_2_3',2,3),('nb_4_5',4,5),('nb_6_7',6,7),('nb_8plus',8,10**9)]:
    for _nplab,_f in [('np1',lambda x:x['np_']==1),('npgt1',lambda x:x['np_']>1)]:
        _sel=[x for x in _rows32 if _lo<=x['nb']<=_hi and _f(x)]
        print(f"CROSS1932 {_lab}_{_nplab} n={len(_sel)} ratio_mean={(np.mean([x['ratio'] for x in _sel]) if _sel else float('nan')):.4f} "
              f"ratio_med={(np.median([x['ratio'] for x in _sel]) if _sel else float('nan')):.4f}")
for _nm in ('ratio','p','ceil','gap'):
    _rho=stats.spearmanr([x['nb'] for x in _rows32],[x[_nm] for x in _rows32]).statistic
    _r=np.corrcoef([x['nb'] for x in _rows32],[x[_nm] for x in _rows32])[0,1]
    print(f"CORR1932 nb_vs_{_nm} spearman={_rho:.4f} pearson={_r:.4f} n=37")
for _i,x in enumerate(sorted(_rows32,key=lambda z:z['ratio']),1):
    print(f"CFG1932 rank_ratio_asc={_i} nb={x['nb']} np={x['np_']} p_sync_mc={x['p']:.4f} ceil={x['ceil']:.4f} "
          f"gap={x['gap']:.4f} ratio={x['ratio']:.4f} anchor={days[x['t']]}")
assert abs(np.mean([x['ratio'] for x in _rows32])-0.5369)<0.00005
assert abs(np.median([x['ratio'] for x in _rows32])-0.4832)<0.00005
assert sum(x['nb']>5 for x in _rows32)==18 and sum(x['nb']<=5 for x in _rows32)==19
assert abs(np.mean([x['ratio'] for x in _rows32 if x['nb']>5])-0.3612)<0.00005
assert abs(np.mean([x['ratio'] for x in _rows32 if x['nb']<=5])-0.7033)<0.00005
print("CHECKS1932 deduped37_unique_cfg=OK ratio_mean0.5369_med0.4832=OK nb_gt5_18_ratio_mean0.3612=OK nb_le5_19_ratio_mean0.7033=OK hist_bins_sum37=OK")
assert sum(sum(_lo<=x['ratio']<_hi for x in _rows32) for _lo,_hi in _bins32)==37
print("TRIALS1932 deduped 37 success-conditioned sync configs (1927 dedup), MC inherited 10000 seeds/config "
      "(no new MC, no exact enumeration), new_param_search=0, bins/strata fixed descriptive, cross-config independence not claimed)")
print("NOTE1932 exact p_sync unverified (not enumerated here, esp. nb>5); ratio>1 values are MC noise around ceil, not exact exceedance; "
      "success-conditioned anchor sample, unconditional rate unverified; pend/pend same-ticket fill/exit assumed identical "
      "(unverified, as 1907/1912/1917/1922/1927); earn pubDate semantics unverified; censored 38 excluded.")

# ================= 1937 tail: composition of 1932 np=1 near-ceiling 10 configs: nb distribution and same-anchor duplicate residue (descriptive only) =================
# Definitions fixed before running. Sample = 1927 deduped 37 configs (one episode per same-anchor
# same-pool key, config-equal weight). Subset S = np=1 AND ratio=p_sync_mc/ceil>=0.95 (1932 near-ceiling
# cluster; inherited cut, not scanned); complement = other 27 deduped configs. nb distribution: exact nb
# counts/shares, fixed bands nb=2-3/4-5/6-7/8+ and inherited nb<=5 vs nb>5 (1912/1917), with p/ceil/gap/
# ratio means per stratum; anchor-year counts. Same-anchor duplicate residue, three layers:
# (a) before dedup: episodes per S config in group215 (same cfg97, which here is also same anchor day+
#     ordered pools), total/removed, group-size distribution, dup groups (size>1), seed distinctness and
#     term/dur/route heterogeneity within S groups, episode share of 215 vs config share 10/37, and
#     episode-weighted vs config-weighted ratio/p means within S (duplicate-weight effect);
# (b) after dedup: distinct anchor days / (t,A,B) keys / cfg97 within S, anchor multiplicity, pairs of
#     S configs sharing an anchor day, S anchor days also present in complement, distinct anchors per config;
# (c) structural residue after dedup: repeated (nb,np,removed_pos,sealed_pos) signatures among S configs
#     on different anchors (sealed_pos = positions in ordered A with luS at anchor day).
# Exact p_sync NOT enumerated, unverified; all values inherited MC estimates (10000 seeds/config).
# No new params, no threshold scan, no rule change, no split-half, no pass claim.
print("DEF1937 sample=1927_deduped_37configs subset_S=np_eq_1_and_ratio_ge_0.95(1932_near_ceiling,inherited_cut) "
      "complement=other27 nb_strata=exact_nb+fixed_bands(2-3/4-5/6-7/8plus)+inherited(nb_le5/nb_gt5) "
      "same_anchor_residue=before_dedup_episodes_per_config+after_dedup_anchor_sharing+repeated_structural_signatures "
      "exact p_sync NOT enumerated, unverified, MC estimate only; descriptive only, no threshold scan, no split-half, no pass claim.")
_kept37=_res27['all215'][1]
assert len(_kept37)==37 and len(set(r['cfg97'] for r in _kept37))==37
def _ratio37(r): return r['p_sync']/r['ceil07']
_S37=[r for r in _kept37 if r['np_']==1 and _ratio37(r)>=0.95]
_C37=[r for r in _kept37 if id(r) not in set(id(x) for x in _S37)]
# identity of the three descriptions of the cluster in 1932
assert len(_S37)==10 and len(_C37)==27
assert set(id(r) for r in _S37)==set(id(r) for r in _kept37 if r['np_']==1)
assert set(id(r) for r in _S37)==set(id(r) for r in _kept37 if _ratio37(r)>=0.8)
assert all(abs(r['ceil07']-1.0/r['nb'])<1e-12 for r in _S37)
print(f"ANCHOR1937 deduped37=OK S_np1_ratio_ge095={len(_S37)} complement={len(_C37)} "
      f"S_eq_np1_set=OK S_eq_ratio_ge08_set=OK ceil_eq_1_over_nb_all_S=OK "
      f"S_ratio_mean={np.mean([_ratio37(r) for r in _S37]):.4f} S_ratio_min={min(_ratio37(r) for r in _S37):.4f} "
      f"S_ratio_max={max(_ratio37(r) for r in _S37):.4f} complement_ratio_max={max(_ratio37(r) for r in _C37):.4f} "
      f"(1932: 10 configs mean0.9966 range0.9684-1.0335, complement max0.6820)")
def _q37(vals):
    a=np.array(vals,float)
    return (f"n={len(a)} mean={a.mean():.4f} sd={a.std(ddof=1) if len(a)>1 else 0:.4f} "
            f"p0={a.min():.4f} p25={np.percentile(a,25):.4f} med={np.median(a):.4f} "
            f"p75={np.percentile(a,75):.4f} p100={a.max():.4f}")
for _nm,_f in [('nb',lambda r:r['nb']),('ratio',_ratio37),('p_sync_mc',lambda r:r['p_sync']),
               ('ceil',lambda r:r['ceil07']),('gap',lambda r:r['ceil07']-r['p_sync'])]:
    print(f"DIST1937 S10 {_nm}[{_q37([_f(r) for r in _S37])}] complement27_mean={np.mean([_f(r) for r in _C37]):.4f}")
def _stratum37(label,sel,denom):
    if not sel:
        print(f"NB1937 {label} n=0 share_of_S=0.0000"); return
    print(f"NB1937 {label} n={len(sel)} share_of_S={len(sel)/10:.4f} share_of_37={len(sel)/37:.4f} "
          f"nb_values={sorted(r['nb'] for r in sel)} ratio_mean={np.mean([_ratio37(r) for r in sel]):.4f} "
          f"ratio_med={np.median([_ratio37(r) for r in sel]):.4f} ratio_min={min(_ratio37(r) for r in sel):.4f} "
          f"ratio_max={max(_ratio37(r) for r in sel):.4f} p_mean={np.mean([r['p_sync'] for r in sel]):.4f} "
          f"ceil_mean={np.mean([r['ceil07'] for r in sel]):.4f} gap_mean={np.mean([r['ceil07']-r['p_sync'] for r in sel]):.4f}")
for _nb in sorted(set(r['nb'] for r in _S37)):
    _stratum37(f"nb_eq_{_nb}",[r for r in _S37 if r['nb']==_nb],10)
for _lab,_lo,_hi in [('nb_2_3',2,3),('nb_4_5',4,5),('nb_6_7',6,7),('nb_8plus',8,10**9)]:
    _stratum37(_lab,[r for r in _S37 if _lo<=r['nb']<=_hi],10)
_stratum37('nb_le5_inherited',[r for r in _S37 if r['nb']<=5],10)
_stratum37('nb_gt5_inherited',[r for r in _S37 if r['nb']>5],10)
print(f"NBCOUNT1937 exact_nb_counts={dict(sorted(_C02(r['nb'] for r in _S37).items()))} "
      f"complement_exact_nb_counts={dict(sorted(_C02(r['nb'] for r in _C37).items()))} "
      f"S_anchor_year_counts={dict(sorted(_C02(days[r['t']][:4] for r in _S37).items()))} "
      f"complement_anchor_year_counts={dict(sorted(_C02(days[r['t']][:4] for r in _C37).items()))}")
# (a) before dedup: episodes per S config
_groups37={r['cfg97']:_cfg07[r['cfg97']] for r in _S37}
_sizes37=sorted((len(g) for g in _groups37.values()),reverse=True)
_ep_before37=sum(_sizes37); _removed37=_ep_before37-len(_S37)
_dup37=[g for g in _groups37.values() if len(g)>1]
print(f"BEFORE1937 S_configs={len(_S37)} episodes_before={_ep_before37} share_of_215={_ep_before37/215:.4f} "
      f"kept_after_dedup={len(_S37)} removed={_removed37}({ _removed37/_ep_before37:.4f}_of_S_episodes) "
      f"config_share_of_37={len(_S37)/37:.4f} group_size_dist={dict(sorted(_C02(_sizes37).items()))} "
      f"group_size[{_q37(_sizes37)}] dup_groups={len(_dup37)}/{len(_S37)} "
      f"episodes_in_dup_groups={sum(len(g) for g in _dup37)} max_group={max(_sizes37)} "
      f"top3_groups_episodes={sum(_sizes37[:3])}({sum(_sizes37[:3])/_ep_before37:.4f}_of_S_episodes)")
print(f"DUPCOMP1937 S_dup_groups_seeds_all_distinct={sum(len(set(x['seed'] for x in g))==len(g) for g in _dup37)}/{len(_dup37)} "
      f"term_heterogeneous={sum(len(set(x['term'] for x in g))>1 for g in _dup37)}/{len(_dup37)} "
      f"dur_heterogeneous={sum(len(set(x['dur'] for x in g))>1 for g in _dup37)}/{len(_dup37)} "
      f"route_heterogeneous={sum(len(set((x['route_b'],x['route_p']) for x in g))>1 for g in _dup37)}/{len(_dup37)} "
      f"terms_all_S_episodes={dict(sorted(_C02(x['term'] for g in _groups37.values() for x in g).items()))} "
      f"distinct_seeds_S_episodes={len(set(x['seed'] for g in _groups37.values() for x in g))}")
_epw_ratio37=float(np.sum([len(g)*_ratio37(g[0]) for g in _groups37.values()])/_ep_before37)
_epw_p37=float(np.sum([len(g)*g[0]['p_sync'] for g in _groups37.values()])/_ep_before37)
print(f"WEIGHT1937 S_episode_weighted_before ratio_mean={_epw_ratio37:.4f} p_mean={_epw_p37:.4f} "
      f"S_config_weighted_after ratio_mean={np.mean([_ratio37(r) for r in _S37]):.4f} "
      f"p_mean={np.mean([r['p_sync'] for r in _S37]):.4f} "
      f"ratio_mean_diff_epw_minus_cfgw={_epw_ratio37-np.mean([_ratio37(r) for r in _S37]):+.4f} "
      f"complement_episodes_before={215-_ep_before37} complement_share_of_215={(215-_ep_before37)/215:.4f}")
# (b) after dedup: same-anchor residue
_anch_S=[r['t'] for r in _S37]; _anch_C=set(r['t'] for r in _C37)
_pairs37=sum(1 for i in range(len(_S37)) for j in range(i+1,len(_S37)) if _S37[i]['t']==_S37[j]['t'])
print(f"AFTER1937 S_kept={len(_S37)} distinct_anchor_days={len(set(_anch_S))} "
      f"anchor_multiplicity_dist={dict(sorted(_C02(_C02(_anch_S).values()).items()))} "
      f"pairs_sharing_anchor_day={_pairs37}/{len(_S37)*(len(_S37)-1)//2} "
      f"S_anchor_days_also_in_complement={len(set(_anch_S)&_anch_C)} "
      f"distinct_t_A_B_keys={len(set((r['t'],tuple(r['A']),tuple(r['B'])) for r in _S37))} "
      f"distinct_cfg97={len(set(r['cfg97'] for r in _S37))} "
      f"configs_spanning_gt1_anchor={sum(1 for g in _groups37.values() if len(set(x['t'] for x in g))>1)}/{len(_S37)} "
      f"all37_distinct_anchor_days={len(set(r['t'] for r in _kept37))}")
# (c) structural signature residue
def _sig37(r):
    return (r['nb'],r['np_'],tuple(r['rempos07']),
            tuple(i for i,x in enumerate(r['A']) if luS[r['t'],x]))
_sigs37={}
for r in _S37: _sigs37.setdefault(_sig37(r),[]).append(r)
_rep37={k:v for k,v in _sigs37.items() if len(v)>1}
print(f"SIG1937 signature=(nb,np,removed_pos,sealed_pos) distinct_signatures={len(_sigs37)}/{len(_S37)} "
      f"repeated_signatures={len(_rep37)} configs_in_repeated_signatures={sum(len(v) for v in _rep37.values())} "
      f"signature_size_dist={dict(sorted(_C02(len(v) for v in _sigs37.values()).items()))} "
      f"sealed_any_configs={sum(1 for r in _S37 if _sig37(r)[3])}/{len(_S37)}")
for _sig,_rs in sorted(_sigs37.items()):
    print(f"SIGROW1937 nb={_sig[0]} np={_sig[1]} removed_pos={list(_sig[2])} sealed_pos={list(_sig[3])} "
          f"configs={len(_rs)} anchors={sorted(days[r['t']] for r in _rs)} "
          f"episodes_before={sorted((len(_groups37[r['cfg97']]) for r in _rs),reverse=True)}")
for _i,r in enumerate(sorted(_S37,key=lambda z:(z['nb'],z['t'])),1):
    _g=_groups37[r['cfg97']]
    print(f"CFG1937 idx={_i} anchor={days[r['t']]} nb={r['nb']} np={r['np_']} removed_pos={r['rempos07']} "
          f"sealed_pos={list(_sig37(r)[3])} p_sync_mc={r['p_sync']:.4f} ceil={r['ceil07']:.4f} "
          f"gap={r['ceil07']-r['p_sync']:+.4f} ratio={_ratio37(r):.4f} episodes_before={len(_g)} "
          f"removed={len(_g)-1} kept_seed={r['seed']} kept_term={r['term']} kept_dur={r['dur']} "
          f"group_seeds={sorted(x['seed'] for x in _g)}")
assert sum(_C02(r['nb'] for r in _S37).values())==10
assert _ep_before37+(215-_ep_before37)==215 and _removed37+len(_S37)==_ep_before37
assert len(set(_anch_S))==10 and _pairs37==0 and len(set(_anch_S)&_anch_C)==0
assert sum(len(v) for v in _sigs37.values())==10
print("CHECKS1937 S10_eq_np1_eq_ratio_ge08=OK nb_counts_sum10=OK ceil_eq_1_over_nb=OK "
      "episodes_before_plus_complement215=OK removed_plus_kept_eq_before=OK "
      "after_dedup_distinct_anchors10_pairs_sharing0_overlap_complement0=OK signature_counts_sum10=OK")
print("TRIALS1937 subset=S 10 near-ceiling configs of deduped 37 (215 success-conditioned sync anchors before dedup), "
      "MC inherited 10000 seeds/config (no new MC, no exact enumeration), new_param_search=0, "
      "cut ratio>=0.95 inherited from 1932 cluster description not scanned, episodes/configs non-independent")
print("NOTE1937 exact p_sync unverified (not enumerated here); ratio>1 values are MC noise around ceil, not exact exceedance; "
      "success-conditioned anchor sample, unconditional rate unverified; pend/pend same-ticket fill/exit assumed identical "
      "(unverified, as 1907/1912/1917/1922/1927/1932); earn pubDate semantics unverified; censored 38 excluded.")

# ================= 1947 tail: does 1942 signature-pair anchor year-diff=2 generalise to other 27 configs? (descriptive only) =================
# Definitions fixed before running. Sample = 1927 deduped 37 configs; S = 1937/1942 np=1 near-ceiling 10
# (3 repeated signatures, each pair anchor years differ by exactly 2, per 1942); complement C = other 27.
# Signature = (nb,np,removed_pos,sealed_pos) exactly as 1937/1942. Question: within C, how many signatures
# repeat, and what are anchor year differences within repeated-signature groups, vs S pairs (all diff=2)?
# Contrast baselines (descriptive counts only): year-diff distribution over all C pairs and over same-(nb,np)
# C pairs. Exact p_sync NOT enumerated, unverified; MC estimates only. No threshold scan, no split-half, no pass claim.
from collections import Counter as _C47
from datetime import date as _date47
from itertools import combinations as _comb47
print("DEF1947 sample=1927_deduped_37configs S=1937_np1_near_ceiling10(1942_3_repeated_sig_pairs_year_diff_all2) "
      "complement_C=other27 signature=(nb,np,removed_pos,sealed_pos) question=within_C_signature_repeats_and_anchor_year_diffs_vs_S "
      "exact_p_sync=NOT_enumerated_unverified MC_estimate_only descriptive_only no_param_scan no_split_half no_pass_claim")
_sigsC47={}
for r in _C37: _sigsC47.setdefault(_sig37(r),[]).append(r)
_repC47={k:v for k,v in _sigsC47.items() if len(v)>1}
_sigsS47={}
for r in _S37: _sigsS47.setdefault(_sig37(r),[]).append(r)
_repS47={k:v for k,v in _sigsS47.items() if len(v)>1}
def _yd47(rs):
    return sorted(abs(int(days[a['t']][:4])-int(days[b['t']][:4])) for a,b in _comb47(sorted(rs,key=lambda z:z['t']),2))
_yd_repC47=sorted(d for v in _repC47.values() for d in _yd47(v))
_yd_repS47=sorted(d for v in _repS47.values() for d in _yd47(v))
_yd_allC47=_yd47(_C37)
_nbnpC47={}
for r in _C37: _nbnpC47.setdefault((r['nb'],r['np_']),[]).append(r)
_rep_nbnpC47={k:v for k,v in _nbnpC47.items() if len(v)>1}
_yd_nbnpC47=sorted(d for v in _rep_nbnpC47.values() for d in _yd47(v))
print(f"ANCHOR1947 deduped37={len(_kept37)} S={len(_S37)} C={len(_C37)} S_distinct_sig={len(_sigsS47)}/10 S_repeated_sig={len(_repS47)} "
      f"S_configs_in_repeated={sum(len(v) for v in _repS47.values())} S_pair_year_diffs={_yd_repS47} "
      f"C_np_min={min(r['np_'] for r in _C37)} cross_S_C_shared_signatures={len(set(_sigsS47)&set(_sigsC47))} "
      f"all37_distinct_anchors={len(set(r['t'] for r in _kept37))} (1942: S 7/10 distinct, 3 pairs, 6 configs, year diffs 2/2/2)")
print(f"SIG1947_C signature=(nb,np,removed_pos,sealed_pos) distinct_signatures={len(_sigsC47)}/27 repeated_signatures={len(_repC47)} "
      f"configs_in_repeated_signatures={sum(len(v) for v in _repC47.values())} signature_size_dist={dict(sorted(_C47(len(v) for v in _sigsC47.values()).items()))} "
      f"sealed_any_configs={sum(1 for r in _C37 if _sig37(r)[3])}/27 nb_range={min(r['nb'] for r in _C37)}-{max(r['nb'] for r in _C37)} "
      f"np_range={min(r['np_'] for r in _C37)}-{max(r['np_'] for r in _C37)}")
for _sig,_rs in sorted(_sigsC47.items()):
    _rs=sorted(_rs,key=lambda z:z['t'])
    print(f"SIGROW1947_C nb={_sig[0]} np={_sig[1]} removed_pos={list(_sig[2])} sealed_pos={list(_sig[3])} configs={len(_rs)} "
          f"anchors={[days[r['t']] for r in _rs]} years={[int(days[r['t']][:4]) for r in _rs]} pair_year_diffs={_yd47(_rs)} "
          f"p_sync_mc={['%.4f'%r['p_sync'] for r in _rs]} ceil={['%.4f'%r['ceil07'] for r in _rs]}")
for _i,r in enumerate(sorted(_C37,key=lambda z:(z['nb'],z['np_'],z['t'])),1):
    _sig=_sig37(r)
    print(f"CFG1947_C idx={_i} anchor={days[r['t']]} year={int(days[r['t']][:4])} nb={r['nb']} np={r['np_']} removed_pos={r['rempos07']} "
          f"sealed_pos={list(_sig[3])} p_sync_mc={r['p_sync']:.4f} ceil={r['ceil07']:.4f} ratio={_ratio37(r):.4f} sig_configs_in_C={len(_sigsC47[_sig])}")
print(f"YEARDIFF1947 S_repeated_pairs n={len(_yd_repS47)} diffs={_yd_repS47} dist={dict(sorted(_C47(_yd_repS47).items()))} share_diff2={sum(d==2 for d in _yd_repS47)}/{len(_yd_repS47)}")
print(f"YEARDIFF1947 C_repeated_sig_pairs n={len(_yd_repC47)} diffs={_yd_repC47} dist={dict(sorted(_C47(_yd_repC47).items()))} "
      f"share_diff2={sum(d==2 for d in _yd_repC47)}/{len(_yd_repC47) if _yd_repC47 else 0}")
print(f"YEARDIFF1947 C_same_nb_np_groups={len(_rep_nbnpC47)} configs={sum(len(v) for v in _rep_nbnpC47.values())} pairs n={len(_yd_nbnpC47)} "
      f"diffs={_yd_nbnpC47} dist={dict(sorted(_C47(_yd_nbnpC47).items()))} share_diff2={sum(d==2 for d in _yd_nbnpC47)}/{len(_yd_nbnpC47) if _yd_nbnpC47 else 0}")
print(f"YEARDIFF1947 C_all_pairs n={len(_yd_allC47)} dist={dict(sorted(_C47(_yd_allC47).items()))} "
      f"share_diff2={sum(d==2 for d in _yd_allC47)}/{len(_yd_allC47)}={sum(d==2 for d in _yd_allC47)/len(_yd_allC47):.4f} "
      f"C_year_counts={dict(sorted(_C47(int(days[r['t']][:4]) for r in _C37).items()))} "
      f"S_year_counts={dict(sorted(_C47(int(days[r['t']][:4]) for r in _S37).items()))}")
for _sig,_rs in sorted(_repC47.items()):
    _rs=sorted(_rs,key=lambda z:z['t'])
    for _a,_b in _comb47(_rs,2):
        print(f"PAIR1947_C signature=(nb={_sig[0]},np={_sig[1]},removed_pos={list(_sig[2])},sealed_pos={list(_sig[3])}) "
              f"anchors={[days[_a['t']],days[_b['t']]]} year_diff={abs(int(days[_a['t']][:4])-int(days[_b['t']][:4]))} "
              f"anchor_gap_days={(_date47.fromisoformat(days[_b['t']])-_date47.fromisoformat(days[_a['t']])).days} "
              f"p_sync_mc=['{_a['p_sync']:.4f}','{_b['p_sync']:.4f}'] ceil={_a['ceil07']:.4f}")
_checks47=[
 ("deduped37_S10_C27",len(_kept37)==37 and len(_S37)==10 and len(_C37)==27),
 ("S_sig7_rep3_configs6",len(_sigsS47)==7 and len(_repS47)==3 and sum(len(v) for v in _repS47.values())==6),
 ("S_pair_year_diffs_all2",_yd_repS47==[2,2,2]),
 ("C_sig_counts_sum27",sum(len(v) for v in _sigsC47.values())==27),
 ("C_anchors27_distinct",len(set(r['t'] for r in _C37))==27),
 ("all37_anchors_distinct",len(set(r['t'] for r in _kept37))==37),
 ("no_cross_S_C_signature",len(set(_sigsS47)&set(_sigsC47))==0),
 ("C_np_all_ge2_S_np_all1",all(r['np_']>=2 for r in _C37) and all(r['np_']==1 for r in _S37)),
 ("C_all_pairs351",len(_yd_allC47)==351),
 ("C_repeated_pair_count_matches_groups",len(_yd_repC47)==sum(len(v)*(len(v)-1)//2 for v in _repC47.values())),
 ("ceil_eq_np_over_nb_C_sealed_empty",all(abs(r['ceil07']-r['np_']/r['nb'])<1e-9 for r in _C37 if not _sig37(r)[3])),
 ("C_sealed_any2",sum(1 for r in _C37 if _sig37(r)[3])==2),
 ("ratio_C_max_le_06820",abs(max(_ratio37(r) for r in _C37)-0.6820)<0.00005+1e-9),
]
assert all(ok for _,ok in _checks47), _checks47
print("CHECKS1947 "+" ".join(f"{k}=OK" for k,_ in _checks47)+f" ({len(_checks47)}/{len(_checks47)})")
print("TRIALS1947 reuse_1937_engine_verbatim_plus_tail new_MC=0 exact_enumeration=0 new_param_search=0 no_split_half no_pass_claim")
print("NOTE1947 exact p_sync unverified (not enumerated; within-signature exact equality unverified); p_sync_mc/ratio are MC estimates; "
      "success-conditioned anchor sample, unconditional rate unverified; year-diff counts descriptive only, small counts, no universality claim beyond listed configs.")
