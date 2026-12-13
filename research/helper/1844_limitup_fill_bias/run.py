"""1844: limit-up unbuyable exclusion bias, before/after.
62 frozen single-stock cold (1765 engine, flat cost, sealed-first -> pend substitute)
vs pretend-sealed-buyable (buy shuffled first at close even if luS) vs skip (no substitute).
W4 (116/44 engine verbatim): band [0.96,0.97] open buy, next-close sell
vs pretend pool = band + sealed-open candidates (open/prevclose>=1.095, buy at open)
vs sealed-only pool (diagnostic). Costs 0.25/0.5/1% flat, 30 seeds, 0 param search.
Anchors must match or stop: 62 current med 2.9899/2.3442/1.4380; W4 current 0.5% 3.7996, 1% 1.9034.
No passing verdict (292). Data ends 2026-11-30."""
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
print("DEF1844 62: luS=traded&(R>=0.095)&(Cf>=Hf*0.999) close-sealed; current=shuffled-first sealed->pend first non-sealed substitute bought next non-sealed traded close (1765 verbatim); pretend=buy shuffled first at t close regardless luS; skip=sealed first -> no buy that attempt, no pend. Hd=10 close sell, limit-down/suspension defer, flat roundtrip cost deducted at exit factor (1+r-cost). rng(k,t) shuffle identical across arms until paths diverge.")
print("DEF1844 W4: cand=LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&Cf[t-1]>=3&rp60[t-1]<=0.5, LU=valid&(R>=0.095); current pool open/Cf[t-1] in [0.96,0.97]; pretend pool=band+sealed-open open/Cf[t-1]>=1.095 bought at open (expanded pool, NOT same-signal: sealed were excluded by band, not attempted); sealed_only=sealed-open only. Exit en+1 close defer missing/limit-down; two-pass lot filter, 1w 100-share lot fraction f, factor 1+f*(r-cost); rng(seed) sequential choice verbatim 44/116.")

# ---------- shared weekly/EW ----------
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

# ---------- 62 features (1765 verbatim) ----------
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
pool_sealed=sum(int(luS[t,c].sum()) for t,c in enumerate(cands) if c is not None and s0<=t<e0)
pool_days=sum(1 for c in cands[s0:e0] if c is not None)
print(f"FUNNEL62 elig_days_med={np.median(elig_b[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} "
      f"gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={pool_days} cand_pool_total={pool_tot} "
      f"cand_pool_sealed={pool_sealed} cand_pool_sealed_share={pool_sealed/pool_tot:.4f}")

def run62(k,cost,mode,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1
    eq=np.zeros(e0-s0+1); att=blk=sub=nosub=entries=pend_entries=sealed_entries=ntr=0
    trade_r=[]; sealed_r=[]; sub_r=[]
    cur_sealed=False; cur_sub=False
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; trade_r.append(r)
            if cur_sealed: sealed_r.append(r)
            if cur_sub: sub_r.append(r)
            hold=-1; cur_sealed=cur_sub=False
        if t<e0:
            if mode=="current" and pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries+=1; pend_entries+=1; cur_sub=True; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; i=cl[0]
                if luS[t,i]:
                    blk+=1
                    if mode=="pretend":
                        hold=i; ent=t; exd=t+Hd; entries+=1; sealed_entries+=1; cur_sealed=True
                    elif mode=="current":
                        rest=[x for x in cl[1:] if not luS[t,x]]
                        if rest: pend=rest[0]; sub+=1
                        else: nosub+=1
                    # skip: nothing
                else:
                    hold=i; ent=t; exd=t+Hd; entries+=1
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,dict(att=att,blk=blk,sub=sub,nosub=nosub,entries=entries,pend_entries=pend_entries,
                   sealed_entries=sealed_entries,ntr=ntr,trade_r=trade_r,sealed_r=sealed_r,sub_r=sub_r)

res62={}
for mode in ["current","pretend","skip"]:
    for cost in [0.0025,0.005,0.01]:
        curves=[]; sts=[]
        for k in range(30):
            eq,st=run62(k,cost,mode); curves.append(eq); sts.append(st)
        curves=np.array(curves); o,fin,mdd=curve_stats(f"62_{mode}_flat{cost}",curves,mret)
        print(f"FUNNEL62 {mode} cost={cost} att_med={np.median([x['att'] for x in sts]):.0f} att_pooled={sum(x['att'] for x in sts)} "
              f"blk_med={np.median([x['blk'] for x in sts]):.0f} blk_pooled={sum(x['blk'] for x in sts)} "
              f"blk_share_pooled={sum(x['blk'] for x in sts)/sum(x['att'] for x in sts):.4f} "
              f"sub_med={np.median([x['sub'] for x in sts]):.0f} nosub_pooled={sum(x['nosub'] for x in sts)} "
              f"entries_med={np.median([x['entries'] for x in sts]):.0f} trades_med={np.median([x['ntr'] for x in sts]):.0f} "
              f"pend_entries_med={np.median([x['pend_entries'] for x in sts]):.0f} sealed_entries_med={np.median([x['sealed_entries'] for x in sts]):.0f} "
              f"sealed_entries_pooled={sum(x['sealed_entries'] for x in sts)}")
        res62[(mode,cost)]=(o,fin,mdd,sts)
ok62=all(abs(res62[("current",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
print(f"ANCHOR62 current meds={[round(res62[('current',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok62}")
if not ok62: print("STOP anchor62 mismatch"); raise SystemExit(1)
for cost in [0.0025,0.005,0.01]:
    for mode in ["pretend","skip"]:
        a=res62[("current",cost)]; b=res62[(mode,cost)]
        pdiff=b[1]-a[1]; pratio=b[1]/a[1]; dmdd=b[2]-a[2]
        print(f"DIFF62 {mode}-current cost={cost} med_diff={b[0]['med']-a[0]['med']:.4f} med_ratio={b[0]['med']/a[0]['med']:.4f} "
              f"paired_diff_med={np.median(pdiff):.4f} paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} "
              f"paired_ratio_med={np.median(pratio):.4f} frac_seeds_{mode}_gt_current={(pdiff>0).mean():.4f} "
              f"frac_seeds_diff_zero={(np.abs(pdiff)<1e-12).mean():.4f} frac_seeds_diff_neg={(pdiff<0).mean():.4f} "
              f"seeds_with_blk_current={sum(x['blk']>0 for x in a[3])}/30 seeds_with_blk_{mode}={sum(x['blk']>0 for x in b[3])}/30 "
              f"mdd_med_diff_pp={100*(b[0]['mdd_med']-a[0]['mdd_med']):.2f} paired_mdd_diff_med_pp={100*np.median(dmdd):.2f} "
              f"seg21_diff={b[0]['segs'][0]-a[0]['segs'][0]:.4f} seg24_diff={b[0]['segs'][1]-a[0]['segs'][1]:.4f}")
# trade-level descriptive at 0.5 (gross r, pooled seeds, not independent)
for mode,field in [("pretend","sealed_r"),("current","sub_r"),("current","trade_r"),("pretend","trade_r")]:
    rr=np.array([r for st in res62[(mode,0.005)][3] for r in st[field]],float)
    if len(rr): print(f"TRADE62 mode={mode} field={field} n_pooled={len(rr)} gross_mean={rr.mean():.4f} gross_med={np.median(rr):.4f} win={(rr>0).mean():.4f} min={rr.min():.4f} max={rr.max():.4f}")

# ---------- W4 ----------
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095); yrs_arr=np.array([int(x[:4]) for x in days])
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_fraction(op):
    if not np.isfinite(op) or op<=0: return 0.0
    sh=int(10000//(op*100))*100
    return sh*op/10000 if sh>0 else 0.0
sig_band={}; sig_sealed={}; buckets=dict(open_missing=0,lt0905=0,low0905_096=0,band=0,high097_1095=0,sealed_ge1095=0)
n_cand=0; cand_days=set()
for t in range(s0+1,e0):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand)==0: continue
    n_cand+=len(cand); cand_days.add(t); op=O[t,cand]/Cf[t-1,cand]
    for r in op:
        if not np.isfinite(r): buckets['open_missing']+=1
        elif r<0.905: buckets['lt0905']+=1
        elif r<0.96: buckets['low0905_096']+=1
        elif r<=0.97: buckets['band']+=1
        elif r<1.095: buckets['high097_1095']+=1
        else: buckets['sealed_ge1095']+=1
    kb=cand[(op>=0.96)&(op<=0.97)]; ks=cand[op>=1.095]
    if len(kb): sig_band[t]=[int(i) for i in kb]
    if len(ks): sig_sealed[t]=[int(i) for i in ks]
sig_pretend={t:sorted(set(sig_band.get(t,[])+sig_sealed.get(t,[]))) for t in set(sig_band)|set(sig_sealed)}
nb=sum(len(v) for v in sig_band.values()); ns=sum(len(v) for v in sig_sealed.values())
print(f"FUNNELW4 n_cand={n_cand} cand_days={len(cand_days)} buckets={buckets} band_n={nb} band_days={len(sig_band)} "
      f"sealed_n={ns} sealed_days={len(sig_sealed)} pretend_n={nb+ns} pretend_days={len(sig_pretend)} "
      f"sealed_share_cand={ns/n_cand:.4f} band_share_cand={nb/n_cand:.4f} sealed_share_band_plus_sealed={ns/(nb+ns):.4f} "
      f"days_both={len(set(sig_band)&set(sig_sealed))} days_sealed_only={len(set(sig_sealed)-set(sig_band))} days_band_only={len(set(sig_band)-set(sig_sealed))}")

def run_w4(signals,cost,sealed_set=None):
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=s0; busy=0
        for en in sorted(signals):
            if en<free or en>=e0:
                if en<e0: busy+=1
                continue
            idx=[i for i in signals[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append(dict(en=en,ex=x,i=i)); free=x+1
        taken=[]; free2=s0
        for tr in tl:
            en,x,i=tr['en'],tr['ex'],tr['i']
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f),yr=int(yrs_arr[en]),
                              sealed=bool(sealed_set and i in sealed_set.get(en,[]))))
            free2=x+1
        # daily mark curve + trade-step mdd
        curve=np.ones(e0-s0+1); base=1.0; eqs=[1.0]
        for tr in taken:
            en,x,i,f=tr['en'],tr['ex'],tr['i'],tr['f']
            for t in range(en,min(x,e0+1)):
                curve[t-s0]=base*(1+f*(Cf[t,i]/O[en,i]-1))
            base*= (1+f*(tr['r']-cost)); eqs.append(base)
            curve[x-s0]=base
            nxt=x+1
            # fill until next entry handled by forward fill below
        # forward fill zeros-of-ones: rebuild by carrying last set value
        last=1.0; setdays=set()
        # simpler: recompute with state
        curve=np.ones(e0-s0+1); base=1.0; ti=0
        taken_sorted=taken
        for t in range(s0,e0+1):
            while ti<len(taken_sorted) and taken_sorted[ti]['ex']<t:
                ti+=1
            if ti<len(taken_sorted) and taken_sorted[ti]['en']<=t<=taken_sorted[ti]['ex']:
                tr=taken_sorted[ti]
                if t<tr['ex']: curve[t-s0]=base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else:
                    base*= (1+tr['f']*(tr['r']-cost)); curve[t-s0]=base
            else:
                curve[t-s0]=base
        eqs=np.array(eqs); tmdd=float((eqs/np.maximum.accumulate(eqs)-1).min()) if len(eqs)>1 else 0.0
        runs.append(dict(terminal=float(base),trades=taken,curve=curve,tmdd=tmdd,busy=busy))
    return runs

def w4_cell(name,signals,cost):
    runs=run_w4(signals,cost,sealed_set=sig_sealed)
    curves=np.array([r['curve'] for r in runs])
    o,fin,mdd_daily=curve_stats(name,curves,mret)
    tmdd=np.array([r['tmdd'] for r in runs])
    # original seg/year by entry-year factor product
    def fac_med(maskfn):
        vals=[]
        for r in runs:
            fac=[1+tr['f']*(tr['r']-cost) for tr in r['trades'] if maskfn(tr['yr'])]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        return float(np.nanmedian(vals))
    seg_o=[fac_med(lambda y:y<=2023),fac_med(lambda y:y>=2024)]
    yr_o=[fac_med(lambda y,yy=yy:y==yy) for yy in range(2021,2027)]
    ntr=[len(r['trades']) for r in runs]; nsealed=[sum(tr['sealed'] for tr in r['trades']) for r in runs]
    print(f"W4DETAIL {name} trades_med={np.median(ntr):.0f} trades_range={min(ntr)}-{max(ntr)} sealed_trades_med={np.median(nsealed):.0f} "
          f"sealed_trade_share_pooled={sum(nsealed)/max(sum(ntr),1):.4f} trade_mdd_med={np.median(tmdd):.4f} trade_mdd_worst={tmdd.min():.4f} "
          f"seg_entryyr={seg_o[0]:.4f}/{seg_o[1]:.4f} yrs_entryyr="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yr_o))+
          f" curve_terminal_med={np.median(fin):.4f} terminal_med={np.median([r['terminal'] for r in runs]):.4f}")
    return o,np.array([r['terminal'] for r in runs]),tmdd,runs,seg_o

resW={}
for mode,sig in [("current",sig_band),("pretend",sig_pretend),("sealed_only",sig_sealed)]:
    for cost in [0.0025,0.005,0.01]:
        resW[(mode,cost)]=w4_cell(f"W4_{mode}_flat{cost}",sig,cost)
okW=(abs(resW[("current",0.005)][0]['med']-3.7996)<0.00005 and abs(resW[("current",0.01)][0]['med']-1.9034)<0.00005
     and nb==247 and ns==611 and n_cand==12993)
print(f"ANCHORW4 current_0.5med={resW[('current',0.005)][0]['med']:.4f} must=3.7996 current_1med={resW[('current',0.01)][0]['med']:.4f} must=1.9034 band={nb} sealed={ns} cand={n_cand} match={okW}")
if not okW: print("STOP anchorW4 mismatch"); raise SystemExit(1)
for cost in [0.0025,0.005,0.01]:
    for mode in ["pretend","sealed_only"]:
        a=resW[("current",cost)]; b=resW[(mode,cost)]
        pdiff=b[1]-a[1]
        print(f"DIFFW4 {mode}-current cost={cost} med_diff={b[0]['med']-a[0]['med']:.4f} med_ratio={b[0]['med']/a[0]['med']:.4f} "
              f"paired_diff_med={np.median(pdiff):.4f} paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} "
              f"frac_seeds_{mode}_gt_current={(pdiff>0).mean():.4f} daily_mdd_med_diff_pp={100*(b[0]['mdd_med']-a[0]['mdd_med']):.2f} "
              f"trade_mdd_med_diff_pp={100*(np.median(b[2])-np.median(a[2])):.2f} seg21_entryyr_diff={b[4][0]-a[4][0]:.4f} seg24_entryyr_diff={b[4][1]-a[4][1]:.4f}")
for label,sig in [("band",sig_band),("sealed_open",sig_sealed)]:
    ev=[]; lot0=0; defer=0; tot=0
    for en,idxs in sig.items():
        for i in idxs:
            tot+=1; x=exit_defer(en,i,en+1)
            if lot_fraction(O[en,i])<=0: lot0+=1
            if x is not None and x>en+1: defer+=1
            if x is not None and x>en: ev.append(float(C[x,i]/O[en,i]-1))
    ev=np.array(ev)
    print(f"EVENTW4 {label} n={tot} usable={len(ev)} gross_mean={ev.mean():.4f} gross_med={np.median(ev):.4f} win={(ev>0).mean():.4f} "
          f"t={ev.mean()/(ev.std(ddof=1)/np.sqrt(len(ev))):.3f} net05_mean={ev.mean()-0.005:.4f} lot0={lot0} lot0_share={lot0/tot:.4f} exit_defer={defer} defer_share={defer/tot:.4f} min={ev.min():.4f} max={ev.max():.4f}")
print("TRIALS1844 arms=62(current/pretend/skip)+W4(current/pretend/sealed_only)=6 arms x costs(0.25/0.5/1%)=18 cells x30 seeds; new_param_search=0; thresholds frozen from 1765/44; event/trade descriptives pooled-seed not independent; no split-half, no passing verdict (292)")
print("NOTE1844 62 pretend buys at sealed close (unachievable queue assumption, upper-bound style counterfactual, direction not guaranteed); W4 pretend expands pool to sealed-open (different signal frequency/composition, sealed trades dominate) so W4 diff mixes inclusion+frequency+occupancy, not pure same-signal fill bias; W4 current band entry itself has zero sealed-entry by construction. Daily-mark mdd for W4 differs from 116 trade-step mdd; both printed (CELL=daily, W4DETAIL=trade-step).")
