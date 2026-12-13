"""1877: determinants of 1872 resync duration: episode sync days vs remaining holding at perturbation / redeployed-ticket holding (descriptive only). Engine + episode definition verbatim from 1872 (anchor reproduction); only episode descriptors + correlation/group-median tail added. No new params, no threshold scan, no pass claim."""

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
                                dur_lb=int(e0-first),censored=True,nb=len(ub),np_=len(up),ub=ub,up=up))
            else:
                eps.append(dict(first=first,first_date=days[first],resync_ent=int(ent_a),resync_date=days[ent_a],
                                dur=int(ent_a-first),cal=int((pd.Timestamp(days[ent_a])-pd.Timestamp(days[first])).days),
                                censored=False,nb=len(ub),np_=len(up),ub=ub,up=up))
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

# ================= 1877 tail: sync-duration determinants (descriptive only) =================
print("DEF1877 per divergence episode (1872 definition unchanged): div_t = pert first-unmatched exit if same (sym,ent) as base first-unmatched "
      "(force/stop truncation), else min(first unmatched ents). rem_base = base_first.ex - div_t (truncation remainder for force/stop; "
      "full remaining holding at divergence entry for persistent arms). redeploy = first pert unmatched trade not identical (sym,ent) to base first "
      "(the ticket bought after early exit, or the alternative ticket itself for persistent arms); redeploy_hold=its ex-ent, "
      "redeploy_lag=its ent-(pert_first.ex if truncation else div_t), redeploy_phase=its ent-base_first.ex. "
      "exit_gap_first=base_first.ex-pert_first.ex (identical to rem_base for truncation episodes by construction), ent_gap_first=pert_first.ent-base_first.ent. "
      "Censored episodes (no resync anchor) excluded from duration correlations/group medians, counted only. Bins fixed descriptive, no threshold scan, no pass claim.")
def descriptors(e):
    ub, up = e['ub'], e['up']
    b0 = ub[0] if ub else None; p0 = up[0] if up else None
    same = bool(b0 and p0 and b0['sym'] == p0['sym'] and b0['ent'] == p0['ent'])
    div_t = p0['ex'] if same else min([t['ent'] for t in (b0, p0) if t])
    red = next((t for t in up if not (b0 and t['sym'] == b0['sym'] and t['ent'] == b0['ent'])), None)
    nan = float('nan')
    return dict(
        dur=float(e['dur']) if not e['censored'] else nan, censored=e['censored'], arm=e['arm'], seed=e['seed'],
        same_first=float(same),
        rem_base=float(b0['ex'] - div_t) if b0 else nan,
        rem_pert=float(0 if same else p0['ex'] - div_t) if p0 else nan,
        age_pert_at_div=float(p0['ex'] - p0['ent']) if same else 0.0,
        base_first_hold=float(b0['ex'] - b0['ent']) if b0 else nan,
        pert_first_hold=float(p0['ex'] - p0['ent']) if p0 else nan,
        exit_gap_first=float(b0['ex'] - p0['ex']) if (b0 and p0) else nan,
        ent_gap_first=float(p0['ent'] - b0['ent']) if (b0 and p0) else nan,
        redeploy_hold=float(red['ex'] - red['ent']) if red else nan,
        redeploy_lag=float(red['ent'] - (p0['ex'] if same else div_t)) if red else nan,
        redeploy_phase=float(red['ent'] - b0['ex']) if (red and b0) else nan,
        nb=float(len(ub)), np_=float(len(up)),
        mean_base_hold=float(np.mean([t['ex'] - t['ent'] for t in ub])) if ub else nan,
        mean_pert_hold=float(np.mean([t['ex'] - t['ent'] for t in up])) if up else nan,
    )
rows = [descriptors(e) for e in all_eps]
assert len(rows) == 1079 and sum(r['censored'] for r in rows) == 38, (len(rows), sum(r['censored'] for r in rows))
_d = np.array([r['dur'] for r in rows if not r['censored']])
assert abs(np.median(_d) - 29.0) < 1e-9 and len(_d) == 1041
print(f"ANCHOR1877 episodes={len(rows)} censored={sum(r['censored'] for r in rows)} dur_n={len(_d)} dur_med={np.median(_d):.1f} (1872: 1079/38/1041/29.0)")
VARS = ['rem_base','rem_pert','age_pert_at_div','base_first_hold','pert_first_hold','exit_gap_first','ent_gap_first',
        'redeploy_hold','redeploy_lag','redeploy_phase','nb','np_','mean_base_hold','mean_pert_hold','same_first']
STRATA = [('all9', rows),
          ('oneoff_force_stop', [r for r in rows if r['arm'].startswith(('force','stop'))]),
          ('persistent', [r for r in rows if r['arm'] in ('earn_filter','pretend_sealed','skip_sealed')]),
          ('force3', [r for r in rows if r['arm'].startswith('force')]),
          ('stop2', [r for r in rows if r['arm'].startswith('stop')]),
          ('earn_filter', [r for r in rows if r['arm'] == 'earn_filter']),
          ('pretend_skip', [r for r in rows if r['arm'] in ('pretend_sealed','skip_sealed')])]
STRATA += [(a, [r for r in rows if r['arm'] == a]) for a in ARMS[1:]]
# first episode per (arm,seed) only: repeated-seed / recurrence sensitivity, descriptive
_seen = set(); first_rows = []
for r in rows:
    if (r['arm'], r['seed']) not in _seen:
        _seen.add((r['arm'], r['seed'])); first_rows.append(r)
STRATA.append(('first_ep_per_arm_seed', first_rows))
def corr_line(label, sel):
    sel = [r for r in sel if not r['censored']]
    for v in VARS:
        pairs = [(r[v], r['dur']) for r in sel if np.isfinite(r[v])]
        x = np.array([p[0] for p in pairs]); y = np.array([p[1] for p in pairs])
        if len(x) < 10 or len(np.unique(x)) < 2:
            print(f"CORR {label} var={v} n={len(x)} rho=na pearson=na x_med={np.median(x) if len(x) else float('nan'):.1f}")
            continue
        rho = stats.spearmanr(x, y).statistic; pea = np.corrcoef(x, y)[0, 1]
        print(f"CORR {label} var={v} n={len(x)} rho={rho:+.3f} pearson={pea:+.3f} x_med={np.median(x):.1f} "
              f"x_p10={np.percentile(x,10):.1f} x_p90={np.percentile(x,90):.1f} x_eq10={np.mean(x==10):.4f} x_nuniq={len(np.unique(x))}")
for label, sel in STRATA:
    print(f"STRATUM {label} episodes={len(sel)} censored={sum(r['censored'] for r in sel)} dur_n={sum(not r['censored'] for r in sel)}")
    corr_line(label, sel)
def group_line(label, sel, var, bins):
    sel = [r for r in sel if not r['censored'] and np.isfinite(r[var])]
    for lo, hi, lab in bins:
        g = [r['dur'] for r in sel if lo < r[var] <= hi] if lo is not None else [r['dur'] for r in sel if r[var] <= hi]
        if not g:
            print(f"GROUP {label} var={var} bin={lab} n=0"); continue
        g = np.array(g)
        print(f"GROUP {label} var={var} bin={lab} n={len(g)} dur_med={np.median(g):.1f} dur_p25={np.percentile(g,25):.1f} "
              f"dur_p75={np.percentile(g,75):.1f} dur_mean={g.mean():.1f} le30={np.mean(g<=30):.4f} gt60={np.mean(g>60):.4f}")
REM_BINS = [(None,0,'<=0'),(0,2,'1-2'),(2,5,'3-5'),(5,9,'6-9'),(9,10,'10'),(10,10**9,'>10')]
HOLD_BINS = [(None,9,'<10'),(9,10,'=10'),(10,12,'11-12'),(12,10**9,'>12')]
LAG_BINS = [(None,0,'0'),(0,3,'1-3'),(3,7,'4-7'),(7,14,'8-14'),(14,10**9,'>14')]
GAP_BINS = [(None,-5,'<=-5'),(-5,-1,'-4..-1'),(-1,0,'0'),(0,4,'1-4'),(4,9,'5-9'),(9,10**9,'>=10')]
N_BINS = [(None,1,'1'),(1,2,'2'),(2,3,'3'),(3,5,'4-5'),(5,10**9,'>=6')]
for label, sel in STRATA[:7] + [('first_ep_per_arm_seed', first_rows)]:
    group_line(label, sel, 'rem_base', REM_BINS)
    group_line(label, sel, 'redeploy_hold', HOLD_BINS)
    group_line(label, sel, 'redeploy_lag', LAG_BINS)
    group_line(label, sel, 'exit_gap_first', GAP_BINS)
    group_line(label, sel, 'nb', N_BINS)
    group_line(label, sel, 'np_', N_BINS)
# descriptive OLS on log duration, standardized betas (collinearity: rem_base==exit_gap_first for truncation eps, never both)
for label, sel in STRATA[:6]:
    for vlist in [['rem_base','redeploy_hold','redeploy_lag'], ['exit_gap_first','redeploy_hold','redeploy_lag']]:
        rr = [r for r in sel if not r['censored'] and all(np.isfinite(r[v]) for v in vlist)]
        if len(rr) < 30: continue
        X = np.array([[r[v] for v in vlist] for r in rr], float); y = np.log(np.array([r['dur'] for r in rr]))
        sd = X.std(0); keep = sd > 0
        Xs = (X[:, keep] - X[:, keep].mean(0)) / sd[keep]
        A = np.hstack([np.ones((len(rr),1)), Xs]); beta, *_ = np.linalg.lstsq(A, y, rcond=None)
        pred = A @ beta; r2 = 1 - ((y - pred)**2).sum() / ((y - y.mean())**2).sum()
        print(f"OLSLOG {label} vars={'+'.join([v for v,k in zip(vlist,keep) if k])} n={len(rr)} R2={r2:.4f} "
              + " ".join(f"beta_{v}={b:+.3f}" for v, b in zip([v for v,k in zip(vlist,keep) if k], beta[1:])))
print("TRIALS1877 episodes=1079 (1041 uncensored) from 9 existing perturbation arms x30 seeds, new_param_search=0, bins fixed descriptive, episodes non-independent (same seed across arms, persistent arms recur, force episodes repeat across seeds)")
print("NOTE1877 Hd=10 by construction: first/redeploy holding periods are 10 unless exit deferred (limit-down/suspension, >10) or truncated by force/stop (<10) or window end; "
      "nb/np_ are mechanically tied to duration (more unmatched rounds = longer episode) and are shown only as accounting identity, not as cause; "
      "pooled correlations confounded by arm mix (earn_filter 676/1079 episodes; rem_base ~10 for persistent vs 1-9 truncation remainder for force/stop), read strata first.")
for label, sel in STRATA[:7]:
    for present in (True, False):
        g = np.array([r['dur'] for r in sel if not r['censored'] and np.isfinite(r['redeploy_hold']) == present])
        if len(g):
            print(f"REDEPLOY_PRESENT {label} present={present} n={len(g)} dur_med={np.median(g):.1f} dur_p25={np.percentile(g,25):.1f} "
                  f"dur_p75={np.percentile(g,75):.1f} le30={np.mean(g<=30):.4f} gt60={np.mean(g>60):.4f}")
for arm in ARMS:
    hs = np.array([t['ex'] - t['ent'] for k in range(30) for t in res[(arm, 0.005)][2][k]], float)
    print(f"HOLDALL arm={arm} n_trades={len(hs)} hold_med={np.median(hs):.1f} eq10={np.mean(hs==10):.4f} lt10={np.mean(hs<10):.4f} gt10={np.mean(hs>10):.4f} min={hs.min():.0f} max={hs.max():.0f}")
