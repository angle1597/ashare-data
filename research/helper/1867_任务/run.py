"""1867: redeployment-path trace of 1862 forced exits (descriptive only). Engine verbatim from 1862 (itself 1847 price3 arm); original docstring follows. 1862: lockup-exit descriptive on 1847 price3 arm. Based on 1847:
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

# ================= 1867 tail: redeployment trace (descriptive only) =================
# Arms: baseline vs force_any only (1862 showed force_low3 identical to force_any;
# st/susp arms not re-run, they are not the -0.2487 headline). Costs 0.25/0.5/1%.
# Main trace at 0.5% cost. Trade selection is cash-independent, so forced
# incidences must be identical across costs (asserted below).
print("DEF1867 trace force_any vs baseline per forced incidence: forced exit date/gross, "
      "original (baseline) exit/gross, remaining return forced-exit->original-exit = (1+r_base)/(1+r_forced)-1, "
      "immediate next buy in force arm (sym/ent/ex/gross, gap trading days from forced exit), baseline next buy, "
      "incremental = next buy not identical (sym,ent) to baseline next. Exact log decomposition per seed: "
      "log(force_term/base_term)=A+B+C, A=sum over episodes log((1+r_forced-cost)/(1+r_base-cost)), "
      "B=sum log(1+r_next-cost) over incremental next buys only (identical next buy B=0), C=residual cascade "
      "(all later path differences incl. displaced baseline trades). Median diff is a difference of medians "
      "(order-statistic reshuffle), NOT additive; additive decomposition is given for mean diff and mean log ratio.")
ARMS=[("baseline",None),("force_any","any")]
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
okf=all(abs(res[("force_any",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.6763),(0.005,2.0955),(0.01,1.2823)])
print(f"ANCHOR62 baseline meds={[round(res[('baseline',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok} "
      f"force_any meds={[round(res[('force_any',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must1862=[2.6763,2.0955,1.2823] match={okf}")
if not (ok and okf): print("STOP anchor mismatch"); raise SystemExit(1)

for cost in [0.0025,0.005,0.01]:
    a=res[("baseline",cost)]; b=res[("force_any",cost)]
    pdiff=b[1]-a[1]
    print(f"DIFF force_any-baseline cost={cost} med_diff={b[0]['med']-a[0]['med']:.4f} med_ratio={b[0]['med']/a[0]['med']:.4f} "
          f"paired_diff_med={np.median(pdiff):.4f} paired_diff_mean={pdiff.mean():.4f} paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} "
          f"frac_gt={(pdiff>0).mean():.4f} frac_zero={(np.abs(pdiff)<1e-12).mean():.4f} frac_neg={(pdiff<0).mean():.4f} "
          f"seg21_diff={b[0]['segs'][0]-a[0]['segs'][0]:.4f} seg24_diff={b[0]['segs'][1]-a[0]['segs'][1]:.4f}")

COST=0.005
def forced_keys(cost):
    return sorted((st['trades'][j]['seed'],st['trades'][j]['sym'],st['trades'][j]['ent'],st['trades'][j]['ex'])
                  for st in res[("force_any",cost)][3] for j in range(len(st['trades'])) if st['trades'][j]['forced'])
k0=forced_keys(0.0025)
print(f"COSTINVARIANT forced incidences identical across 0.25/0.5/1%: "
      f"{all(forced_keys(c)==k0 for c in [0.0025,0.005,0.01])} n={len(k0)}")

base_fin=res[("baseline",COST)][1]; force_fin=res[("force_any",COST)][1]
base_tr=[st['trades'] for st in res[("baseline",COST)][3]]
force_tr=[st['trades'] for st in res[("force_any",COST)][3]]
# terminal = product of trade factors (open_end=0 both arms, asserted via FUNNELRUN)
for k in range(30):
    for fin,trs in [(base_fin[k],base_tr[k]),(force_fin[k],force_tr[k])]:
        prod=float(np.prod([1+t['r']-COST for t in trs]))
        assert abs(prod-fin)<1e-9, (k,prod,fin)
print("PRODUCTCHECK terminal=prod(1+r-cost) over trades, all 30 seeds x 2 arms: True")

def logfac(t): return float(np.log(1+t['r']-COST))
inc=[]  # one row per forced incidence
for k in range(30):
    for j,t in enumerate(force_tr[k]):
        if not t['forced']: continue
        bmatch=[(i,x) for i,x in enumerate(base_tr[k]) if x['sym']==t['sym'] and x['ent']==t['ent']]
        assert len(bmatch)==1, (k,t['sym'])
        bi,b=bmatch[0]
        nxt=force_tr[k][j+1] if j+1<len(force_tr[k]) else None
        bnxt=base_tr[k][bi+1] if bi+1<len(base_tr[k]) else None
        ev_days=[d for d in range(t['ent']+1,b['ex']+1) if EV['any'][d,t['i']]]
        d0=ev_days[0]
        ev_types="+".join(ev for ev in ["low3","st","susp"] if EV[ev][d0,t['i']])
        incr = not (nxt is not None and bnxt is not None and nxt['sym']==bnxt['sym'] and nxt['ent']==bnxt['ent'])
        # resync: first force trade after episode whose (sym,ent) appears in baseline after episode
        f_after=force_tr[k][j+1:]; b_after=base_tr[k][bi+1:]
        b_keys=[(x['sym'],x['ent']) for x in b_after]
        rs_f=rs_b=None
        for fi,x in enumerate(f_after):
            if (x['sym'],x['ent']) in b_keys:
                rs_f=fi; rs_b=b_keys.index((x['sym'],x['ent'])); break
        if rs_f is None:
            win_f=f_after; win_b=b_after; ident_after=False; rs_date="none"
        else:
            win_f=f_after[:rs_f]; win_b=b_after[:rs_b]
            ident_after=([(x['sym'],x['ent'],x['ex']) for x in f_after[rs_f:]]==
                         [(x['sym'],x['ent'],x['ex']) for x in b_after[rs_b:]])
            rs_date=f_after[rs_f]['ent_date']+"_"+f_after[rs_f]['sym']
        A=logfac(t)-logfac(b)
        B=logfac(nxt) if (incr and nxt is not None) else 0.0
        win_log=sum(logfac(x) for x in win_f)-sum(logfac(x) for x in win_b)
        inc.append(dict(seed=k,sym=t['sym'],ent=t['ent'],ent_date=t['ent_date'],
                        first_ev=days[d0],ev_types=ev_types,forced_ex=t['ex'],forced_ex_date=t['ex_date'],
                        r_forced=t['r'],base_ex=b['ex'],base_ex_date=b['ex_date'],r_base=b['r'],
                        remain=(1+b['r'])/(1+t['r'])-1,saved=b['ex']-t['ex'],
                        nxt=nxt,bnxt=bnxt,incr=incr,A=A,B=B,win_log=win_log,Cinc=win_log-B,
                        rs_f=rs_f,rs_b=rs_b,rs_date=rs_date,ident_after=ident_after,
                        comb=((1+t['r']-COST)*(1+nxt['r']-COST)/(1+b['r']-COST)) if (incr and nxt is not None) else None))

from collections import Counter, defaultdict
eps=defaultdict(list)
for r in inc: eps[(r['sym'],r['ent_date'])].append(r)
print(f"EPISODES n_independent={len(eps)} n_incidences={len(inc)} n_seeds_affected={len(set(r['seed'] for r in inc))}")
for (sym,ent_date),rows in sorted(eps.items(),key=lambda kv:kv[0][1]):
    r0=rows[0]; nxt_r=np.array([r['nxt']['r'] for r in rows if r['nxt']])
    print(f"EPISODE sym={sym} ent={ent_date} first_event={r0['first_ev']}({r0['ev_types']}) forced_ex={r0['forced_ex_date']} "
          f"r_forced={r0['r_forced']:.4f} base_ex={r0['base_ex_date']} r_base={r0['r_base']:.4f} remain={r0['remain']:.4f} saved_days={r0['saved']} "
          f"seeds={sorted(r['seed'] for r in rows)} n_seeds={len(rows)} "
          f"next_gap_days={sorted(set(r['nxt']['ent']-r['forced_ex'] for r in rows))} next_ex={sorted(set(r['nxt']['ex_date'] for r in rows))} "
          f"next_r_mean={nxt_r.mean():.4f} next_r_med={np.median(nxt_r):.4f} next_r_min={nxt_r.min():.4f} next_r_max={nxt_r.max():.4f} "
          f"next_win={(nxt_r>0).mean():.4f} n_distinct_next={len(set((r['nxt']['sym'],r['nxt']['ent_date']) for r in rows))} "
          f"incremental={sum(r['incr'] for r in rows)}/{len(rows)} A_log={r0['A']:.4f} B_log_mean={np.mean([r['B'] for r in rows]):.4f} "
          f"Cinc_log_mean={np.mean([r['Cinc'] for r in rows]):.4f} Cinc_log_med={np.median([r['Cinc'] for r in rows]):.4f} "
          f"resync={sorted(set(r['rs_date'] for r in rows))} f_trades_before_resync={sorted(set(r['rs_f'] for r in rows))} "
          f"b_trades_before_resync={sorted(set(r['rs_b'] for r in rows))} identical_after_resync={all(r['ident_after'] for r in rows)}")
    for (nsym,nent,nex,nr),cnt in sorted(Counter((r['nxt']['sym'],r['nxt']['ent_date'],r['nxt']['ex_date'],round(r['nxt']['r'],4)) for r in rows).items()):
        print(f"NEXTDISTINCT ep={sym} next={nsym} ent={nent} ex={nex} r={nr:.4f} n_seeds={cnt} "
              f"seeds={sorted(r['seed'] for r in rows if r['nxt']['sym']==nsym and r['nxt']['ent_date']==nent)}")

for r in sorted(inc,key=lambda x:(x['ent_date'],x['sym'],x['seed'])):
    n,bn=r['nxt'],r['bnxt']
    print(f"TRACE seed={r['seed']} ep={r['sym']} ent={r['ent_date']} first_ev={r['first_ev']}({r['ev_types']}) "
          f"forced_ex={r['forced_ex_date']} r_forced={r['r_forced']:.4f} base_ex={r['base_ex_date']} r_base={r['r_base']:.4f} "
          f"remain={r['remain']:.4f} saved={r['saved']}d next={n['sym']} next_ent={n['ent_date']} next_ex={n['ex_date']} "
          f"next_r={n['r']:.4f} gap={n['ent']-r['forced_ex']}d next_ex_vs_base_ex={n['ex']-r['base_ex']:+d}d incremental={r['incr']} "
          f"base_next={bn['sym']} base_next_ent={bn['ent_date']} base_next_ex={bn['ex_date']} base_next_r={bn['r']:.4f} "
          f"comb_ratio_vs_base_ep={'NA' if r['comb'] is None else format(r['comb'],'.4f')} "
          f"A_log={r['A']:.4f} B_log={r['B']:.4f} Cinc_log={r['Cinc']:.4f} resync={r['rs_date']} "
          f"f_before_rs={r['rs_f']} b_before_rs={r['rs_b']}")

# per-seed exact decomposition + exclusive categories
seed_eps={k:sorted(set(r['sym'] for r in inc if r['seed']==k)) for k in range(30)}
def cat(k):
    s=seed_eps[k]
    return "none" if not s else "+".join(s)
seed_rows=[]
for k in range(30):
    rows=[r for r in inc if r['seed']==k]
    A=sum(r['A'] for r in rows); B=sum(r['B'] for r in rows)
    tot=float(np.log(force_fin[k]/base_fin[k])); C=tot-A-B
    # cross-check C against sum of per-incidence cascade windows
    assert abs(C-sum(r['Cinc'] for r in rows))<1e-9,(k,C,rows)
    seed_rows.append(dict(seed=k,cat=cat(k),base=float(base_fin[k]),force=float(force_fin[k]),
                          diff=float(force_fin[k]-base_fin[k]),ratio=float(force_fin[k]/base_fin[k]),
                          logtot=tot,A=A,B=B,C=C,nbase=len(base_tr[k]),nforce=len(force_tr[k])))
    print(f"SEED seed={k} cat={cat(k)} base={base_fin[k]:.4f} force={force_fin[k]:.4f} diff={force_fin[k]-base_fin[k]:+.4f} "
          f"ratio={force_fin[k]/base_fin[k]:.4f} logtot={tot:+.4f} A={A:+.4f} B={B:+.4f} C={C:+.4f} "
          f"n_trades_base={len(base_tr[k])} n_trades_force={len(force_tr[k])}")

for c in sorted(set(r['cat'] for r in seed_rows)):
    rows=[r for r in seed_rows if r['cat']==c]
    print(f"CAT cat={c} n_seeds={len(rows)} seeds={sorted(r['seed'] for r in rows)} "
          f"diff_mean={np.mean([r['diff'] for r in rows]):+.4f} diff_med={np.median([r['diff'] for r in rows]):+.4f} "
          f"diff_sum={sum(r['diff'] for r in rows):+.4f} contrib_to_overall_mean_diff={sum(r['diff'] for r in rows)/30:+.4f} "
          f"logtot_mean={np.mean([r['logtot'] for r in rows]):+.4f} A_mean={np.mean([r['A'] for r in rows]):+.4f} "
          f"B_mean={np.mean([r['B'] for r in rows]):+.4f} C_mean={np.mean([r['C'] for r in rows]):+.4f} "
          f"ratio_med={np.median([r['ratio'] for r in rows]):.4f}")

alldiff=np.array([r['diff'] for r in seed_rows])
print(f"DECOMP cost=0.005 med_base={np.median(base_fin):.4f} med_force={np.median(force_fin):.4f} "
      f"med_diff={np.median(force_fin)-np.median(base_fin):+.4f} paired_diff_med={np.median(alldiff):+.4f} "
      f"paired_diff_mean={alldiff.mean():+.4f} diff_sum={alldiff.sum():+.4f} "
      f"mean_logtot={np.mean([r['logtot'] for r in seed_rows]):+.4f} mean_A={np.mean([r['A'] for r in seed_rows]):+.4f} "
      f"mean_B={np.mean([r['B'] for r in seed_rows]):+.4f} mean_C={np.mean([r['C'] for r in seed_rows]):+.4f} "
      f"sum_logtot={sum(r['logtot'] for r in seed_rows):+.4f} sum_A={sum(r['A'] for r in seed_rows):+.4f} "
      f"sum_B={sum(r['B'] for r in seed_rows):+.4f} sum_C={sum(r['C'] for r in seed_rows):+.4f} "
      f"n_neg={int((alldiff<0).sum())} n_zero={int((np.abs(alldiff)<1e-12).sum())} n_pos={int((alldiff>0).sum())}")
aff=[r for r in seed_rows if r['cat']!='none']
print(f"DECOMP_AFFECTED n={len(aff)} mean_logtot={np.mean([r['logtot'] for r in aff]):+.4f} "
      f"mean_A={np.mean([r['A'] for r in aff]):+.4f} mean_B={np.mean([r['B'] for r in aff]):+.4f} "
      f"mean_C={np.mean([r['C'] for r in aff]):+.4f} diff_mean={np.mean([r['diff'] for r in aff]):+.4f}")
for name,fin in [("baseline",base_fin),("force_any",force_fin)]:
    order=sorted(range(30),key=lambda k:fin[k])
    lo,hi=order[14],order[15]
    print(f"MEDIANCONSTIT arm={name} median={(fin[lo]+fin[hi])/2:.4f} lower_seed={lo} lower_val={fin[lo]:.4f} "
          f"lower_cat={cat(lo)} lower_paired_diff={force_fin[lo]-base_fin[lo]:+.4f} upper_seed={hi} upper_val={fin[hi]:.4f} "
          f"upper_cat={cat(hi)} upper_paired_diff={force_fin[hi]-base_fin[hi]:+.4f}")
print("TRIALS1867 arms=2 (baseline, force_any from 1862) x costs(0.25/0.5/1%)=6 cells x30 seeds; trace at 0.5%; "
      "new_param_search=0; pooled incidences not independent (16 incidences, 3 episodes, 14 seeds); "
      "no split-half, no passing verdict (292), rule unchanged, descriptive only")
print("NOTE1867 next-buy return is its full Hd=10 holding return (exits after original exit for sh600193: +6 trading days), "
      "not return truncated at original exit; remain is gross, A/B/C are net-of-cost log factors; "
      "cascade C is path dependence of the shuffled-first single-slot engine, not a causal effect of the next buy alone; "
      "suspension/ST/RAW definitions and sellability approx inherited from 1862 (unverified items there carry over).")
