"""1778 signal-delay sensitivity for 62 single-ticket (1765 engine).
Baseline d=0: entry day t uses mask/gate as of t-1 (existing T+1), buy t close.
Extra delay d=1/2/3: entry day t uses mask/gate as of t-1-d (stale signal pool);
elig/tradability rechecked on entry day t, pick drawn on entry day from stale pool
(identity not frozen at signal date -- disclosed limitation), hold 10 trading days
from actual entry, all other mechanics verbatim from 1765/1777.
Cells: d in {0,1,2,3} x {flat (0.25/0.5/1% tiers from trade returns),
real fee+lot+slip0.1% 1w, real 10w} x 30 seeds = 360 paths.
Pre-specified delays, no search, description only, no passing verdict (292).
Anchors d=0 must reproduce 1765 or script stops. Data ends 2026-11-30."""
import os, time, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

T_START = time.time(); NSEED = 30; DELAYS = [0, 1, 2, 3]
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"window={days[s0]}..{days[e0]} ndays={e0-s0+1} nseed={NSEED} delays={DELAYS}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
       & (pct_within(off60, elig) <= 0.2)
print(f"FUNNEL_POOL elig_days_med={np.median(elig[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} gate_days={int(above[s0:e0].sum())}/{e0-s0}")

def cands_delay(delay):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1-delay
        if s < 0 or not above[s]: continue
        idx = np.where(mask[s] & traded[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    return cands

def buy_fees(notional, day):
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, notional*0.00025) + notional*tr
def sell_fees(sn, day):
    stamp = 0.001 if day < "2023-08-28" else 0.0005
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, sn*0.00025) + sn*(stamp+tr)

def run_one(k, cands, kind, param, Hd=10):
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold = -1; ent = 0; exd = 0; pend = -1
    notional = 0.0; leftover = 0.0
    eq = np.zeros(e0-s0+1)
    ntr = att = blk = sub = nosub = decide = skip = entries = 0
    hold_days = pend_days = 0
    closed_rs = []
    def try_buy(i, t):
        nonlocal decide, skip, hold, ent, exd, notional, leftover, entries
        decide += 1
        if kind == "flat":
            hold = i; ent = t; exd = t+Hd; entries += 1; return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0):
            skip += 1; return False
        sh = int(cash // (100*px*(1+slip)))
        while sh > 0 and sh*100*px*(1+slip) + buy_fees(sh*100*px*(1+slip), days[t]) > cash: sh -= 1
        if sh == 0:
            skip += 1; return False
        notional = sh*100*px
        buyfee = buy_fees(notional*(1+slip), days[t])
        leftover = cash - notional*(1+slip) - buyfee
        hold = i; ent = t; exd = t+Hd; entries += 1
        return True
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1
            if kind == "flat":
                cash *= (1+r-param); closed_rs.append(float(r))
            else:
                sn = notional*(1+r)*(1-slip); sf = sell_fees(sn, days[t])
                cash = leftover + sn - sf
            hold = -1; ntr += 1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t)
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                att += 1; i = cl[0]
                if luS[t, i]:
                    blk += 1
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]; sub += 1
                    else: nosub += 1
                else:
                    try_buy(i, t)
        hold_days += 1 if hold >= 0 else 0
        pend_days += 1 if pend >= 0 else 0
        if hold >= 0:
            v = cash*P[t, hold]/P[ent, hold] if kind == "flat" \
                else leftover + notional*P[t, hold]/P[ent, hold]
        else:
            v = cash
        eq[t-s0] = v if kind == "flat" else v/float(param[0])
    open_factor = float(P[e0, hold]/P[ent, hold]) if hold >= 0 else 1.0
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub, decide=decide,
                    skip=skip, entries=entries, hold_days=hold_days,
                    pend_days=pend_days, closed_rs=closed_rs,
                    open_factor=open_factor, open_at_end=int(hold >= 0))

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly_from(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def seg_year_medians(cur):
    segs, yrs = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs
def mdds(cur):
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    return (ext/np.maximum.accumulate(ext, axis=1)-1).min(axis=1)
def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")

eqw = np.cumprod(1+mret[s0:e0+1])
eqw_mdd = float(mdds(eqw[None, :])[0]); we = weekly_from(eqw[None, :])[0]
print(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} nweeks={len(GROUPS)}")

RES = {}
for delay in DELAYS:
    cands = cands_delay(delay)
    sizes = [len(cands[t]) for t in range(s0, e0) if cands[t] is not None]
    print(f"CANDS d={delay} days_with_cands={len(sizes)} pool_med={np.median(sizes):.0f} "
          f"p10={np.percentile(sizes,10):.0f} p90={np.percentile(sizes,90):.0f} "
          f"min={min(sizes)} max={max(sizes)}")
    for name, kind, param in [("flat", "flat", 0.005),
                              ("lot10000", "real_lot", (10000.0, 0.001)),
                              ("lot100000", "real_lot", (100000.0, 0.001))]:
        curves = np.empty((NSEED, e0-s0+1)); sts = []
        for k in range(NSEED):
            eq, st = run_one(k, cands, kind, param); curves[k] = eq; sts.append(st)
        term = curves[:, -1]; md = mdds(curves)
        segs, yrs = seg_year_medians(curves)
        wkly = weekly_from(curves)
        t0 = np.array([tstat(wkly[k]) for k in range(NSEED)])
        te = np.array([tstat(wkly[k]-we) for k in range(NSEED)])
        RES[(delay, name)] = dict(curves=curves, term=term, sts=sts)
        print(f"CELL d={delay} {name} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} "
              f"p90={np.percentile(term,90):.4f} min={term.min():.4f} max={term.max():.4f} "
              f"frac_below1={np.mean(term<1):.4f} frac_ge2={np.mean(term>=2):.4f} "
              f"mdd_med={np.median(md):.4f} mdd_worst={md.min():.4f} "
              f"trades_med={np.median([x['ntr'] for x in sts]):.0f} "
              f"entries_med={np.median([x['entries'] for x in sts]):.0f} "
              f"att_med={np.median([x['att'] for x in sts]):.0f} "
              f"blk_med={np.median([x['blk'] for x in sts]):.0f} "
              f"hold_days_med={np.median([x['hold_days'] for x in sts]):.0f} "
              f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
              f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} nweeks={len(GROUPS)}")
        print(f"SEG d={delay} {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
              + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)))
        if name == "flat":
            for cost in (0.0025, 0.005, 0.01):
                tc = np.array([np.prod([1+r-cost for r in st["closed_rs"]])*st["open_factor"]
                               if st["closed_rs"] else st["open_factor"] for st in sts])
                RES[(delay, f"flat{cost}")] = tc
                print(f"FLATTIER d={delay} cost={cost:.4f} term_med={np.median(tc):.4f} "
                      f"p10={np.percentile(tc,10):.4f} p90={np.percentile(tc,90):.4f}")

# anchors d=0 vs 1765
anch = [(RES[(0,"flat0.0025")], 2.9899), (RES[(0,"flat0.005")], 2.3442),
        (RES[(0,"flat0.01")], 1.4380), (RES[(0,"lot10000")]["term"], 2.4260),
        (RES[(0,"lot100000")]["term"], 2.7549)]
ok = all(abs(np.median(v)-a) < 0.00005 for v, a in anch) and abs(eqw[-1]-1.3631) < 0.00005
print(f"ANCHOR_ALL match={ok} " + " ".join(f"{np.median(v):.4f}vs{a}" for v, a in anch)
      + f" eqw={eqw[-1]:.4f}vs1.3631")
assert ok, "anchor mismatch, stop"

# paired decay vs d=0, same seed
for delay in DELAYS[1:]:
    for name in ["flat0.005", "lot10000", "lot100000"]:
        cur = RES[(delay, name)] if name.startswith("flat") else RES[(delay, name)]["term"]
        base = RES[(0, name)] if name.startswith("flat") else RES[(0, name)]["term"]
        ratio = cur/base
        print(f"DECAY d={delay} {name} paired_ratio_med={np.median(ratio):.4f} "
              f"p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} "
              f"frac_seeds_lower={np.mean(cur<base):.4f} "
              f"term_med {np.median(base):.4f}->{np.median(cur):.4f} "
              f"delta_med={np.median(cur)-np.median(base):+.4f}")
# ---- B: frozen decision list execution delay (robustness, same delays) ----
def run_one_frozen(k, cands, kind, param, delay, Hd=10):
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold=-1; ent=0; exd=0; pend=-1; wait_list=None; wait_day=-1
    notional=0.0; leftover=0.0; eq=np.zeros(e0-s0+1)
    ntr=att=blk=sub=nosub=decide=skip=entries=0; hold_days=pend_days=0; closed_rs=[]
    def try_buy(i,t):
        nonlocal decide,skip,hold,ent,exd,notional,leftover,entries
        decide+=1
        if kind=="flat":
            hold=i; ent=t; exd=t+Hd; entries+=1; return True
        px=RAW[t,i]
        if not (np.isfinite(px) and px>0): skip+=1; return False
        sh=int(cash//(100*px*(1+slip)))
        while sh>0 and sh*100*px*(1+slip)+buy_fees(sh*100*px*(1+slip),days[t])>cash: sh-=1
        if sh==0: skip+=1; return False
        notional=sh*100*px; leftover=cash-notional*(1+slip)-buy_fees(notional*(1+slip),days[t])
        hold=i; ent=t; exd=t+Hd; entries+=1; return True
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1
            if kind=="flat": cash*=(1+r-param); closed_rs.append(float(r))
            else:
                sn=notional*(1+r)*(1-slip); cash=leftover+sn-sell_fees(sn,days[t])
            hold=-1; ntr+=1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                i=pend; pend=-1
                if elig[t,i]: try_buy(i,t)
                else: skip+=1
            if wait_list is not None and t>=wait_day and hold<0 and pend<0:
                cl=wait_list; wait_list=None
                ok=[i for i in cl if elig[t,i] and traded[t,i] and not luS[t,i]]
                if ok:
                    if ok[0]!=cl[0]: sub+=1
                    try_buy(ok[0],t)
                else:
                    lu=[i for i in cl if elig[t,i] and traded[t,i] and luS[t,i]]
                    if lu: pend=lu[0]; blk+=1
                    else: nosub+=1; skip+=1
            if cands[t] is not None and hold<0 and pend<0 and wait_list is None:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; wait_list=cl; wait_day=t+delay
        hold_days+=1 if hold>=0 else 0; pend_days+=1 if (pend>=0 or wait_list is not None) else 0
        v=(cash*P[t,hold]/P[ent,hold] if kind=="flat" else leftover+notional*P[t,hold]/P[ent,hold]) if hold>=0 else cash
        eq[t-s0]=v if kind=="flat" else v/float(param[0])
    open_factor=float(P[e0,hold]/P[ent,hold]) if hold>=0 else 1.0
    return eq, dict(ntr=ntr,att=att,blk=blk,sub=sub,nosub=nosub,decide=decide,skip=skip,
                    entries=entries,hold_days=hold_days,pend_days=pend_days,
                    closed_rs=closed_rs,open_factor=open_factor,open_at_end=int(hold>=0))
cands0=cands_delay(0)
for delay in DELAYS[1:]:
    for name,kind,param in [("flat","flat",0.005),("lot10000","real_lot",(10000.0,0.001)),("lot100000","real_lot",(100000.0,0.001))]:
        curves=np.empty((NSEED,e0-s0+1)); sts=[]
        for k in range(NSEED):
            eq,st=run_one_frozen(k,cands0,kind,param,delay); curves[k]=eq; sts.append(st)
        term=curves[:,-1]; md=mdds(curves); segs,yrs=seg_year_medians(curves)
        wkly=weekly_from(curves)
        t0=np.array([tstat(wkly[k]) for k in range(NSEED)])
        te=np.array([tstat(wkly[k]-we) for k in range(NSEED)])
        RES[("B",delay,name)]=dict(curves=curves,term=term,sts=sts)
        print(f"CELLB d={delay} {name} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} "
              f"p90={np.percentile(term,90):.4f} min={term.min():.4f} max={term.max():.4f} "
              f"frac_below1={np.mean(term<1):.4f} frac_ge2={np.mean(term>=2):.4f} "
              f"mdd_med={np.median(md):.4f} mdd_worst={md.min():.4f} "
              f"trades_med={np.median([x['ntr'] for x in sts]):.0f} entries_med={np.median([x['entries'] for x in sts]):.0f} "
              f"att_med={np.median([x['att'] for x in sts]):.0f} blk_med={np.median([x['blk'] for x in sts]):.0f} "
              f"sub_med={np.median([x['sub'] for x in sts]):.0f} nosub_med={np.median([x['nosub'] for x in sts]):.0f} "
              f"hold_days_med={np.median([x['hold_days'] for x in sts]):.0f} "
              f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} wk_t_vsEQW_p10={np.percentile(te,10):.3f} nweeks={len(GROUPS)}")
        print(f"SEGB d={delay} {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
              +" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs)))
        if name=="flat":
            for cost in (0.0025,0.005,0.01):
                tc=np.array([np.prod([1+r-cost for r in st["closed_rs"]])*st["open_factor"] if st["closed_rs"] else st["open_factor"] for st in sts])
                RES[("B",delay,f"flat{cost}")]=tc
                print(f"FLATTIERB d={delay} cost={cost:.4f} term_med={np.median(tc):.4f} p10={np.percentile(tc,10):.4f} p90={np.percentile(tc,90):.4f}")
for delay in DELAYS[1:]:
    for name in ["flat0.005","lot10000","lot100000"]:
        cur=RES[("B",delay,name)] if name.startswith("flat") else RES[("B",delay,name)]["term"]
        base=RES[(0,name)] if name.startswith("flat") else RES[(0,name)]["term"]
        ratio=cur/base
        print(f"DECAYB d={delay} {name} paired_ratio_med={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} "
              f"p90={np.percentile(ratio,90):.4f} frac_seeds_lower={np.mean(cur<base):.4f} "
              f"term_med {np.median(base):.4f}->{np.median(cur):.4f} delta_med={np.median(cur)-np.median(base):+.4f}")
print(f"TRIALS A_delays=4(incl d0) B_delays=3 configs=21 paths=630 seeds=30 flat_tiers_derived=3/cell no_search prior_cumulative=unverified")
print(f"ELAPSED {time.time()-T_START:.1f}s")
