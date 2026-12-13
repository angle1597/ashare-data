"""1800 entry-phase variance contribution (extends 1795; engine verbatim + start-offset arg).
Design (pre-specified, description only): (1) start-offset factorial phi=0..10 x pick seeds 0..29, verbatim engine, flat0.5% primary + lot10000 check; two-way ANOVA SS shares + variance components for log terminal. (2) forced-comb cross: baseline attempt-day schedules (30 phases) x pick seeds 0..29, flat only, simplified pend mechanics (diagonal deviation vs baseline reported). (3) baseline regression of log terminal on attempt-day pool-quality sum. (4) persistent whole-comb shift delta=0..10 (roll to next candidate day) x seeds, flat. No search, no passing verdict (292: no split-half run).
---1795 doc--- (extends 1791; engine mechanics verbatim).
Bridge: pool candidate-day mean diff -> day-weighted -> attempt-day -> engine per-trade -> count/occupancy -> mean paired drop -> median paired drop; plus right-tail trimming (pool & per-seed trades) and seed-noise (paired D distribution, bootstrap median, split seeds). Description only.
---1791 doc---
1791 delay-cause decomposition of 1778 delay-1 halving (62 single-ticket, 1765/1778 engine verbatim mechanics).
2x2 factorial on log terminal: 00 fresh signal(mask/gate t-1)+entry t close (baseline, existing T+1);
A signal-expiry only: stale mask/gate t-2, entry t (1778 A d=1, identity redrawn from stale pool);
B entry-drift only: fresh list frozen at decision t, entry t+1 close (1778 B d=1, slot occupied while waiting);
AB both: stale list frozen at decision t (mask/gate t-2), entry t+1. AB is a factorial corner (signal age 3d at entry),
not a real execution scenario; it exists only so Shapley shares sum to the AB-vs-00 total.
Shapley per seed: phi_sig=0.5[(A-00)+(AB-B)], phi_ent=0.5[(B-00)+(AB-A)] on log terminal; phi_sig+phi_ent=AB-00.
Pool layer (deterministic, all candidate-days): fresh vs stale pool overlap/Jaccard and 10d forward return from entry t;
fresh pool missed day t->t+1 and tail day t+10->t+11 (entry-price drift identity for a matched trade:
logret(entry t+1,exit t+11)-logret(entry t,exit t+10) = -(logP[t+1]-logP[t]) + (logP[t+11]-logP[t+10])).
Pre-specified, no search, description only, no passing verdict (292). Anchors must reproduce 1778 or stop."""
import os, time, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

T_START = time.time(); NSEED = 30; DELAYS = [0, 1]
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

def run_one(k, cands, kind, param, Hd=10, s_start=None):
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold = -1; ent = 0; exd = 0; pend = -1
    notional = 0.0; leftover = 0.0
    eq = np.zeros(e0-s0+1)
    ntr = att = blk = sub = nosub = decide = skip = entries = 0
    hold_days = pend_days = 0
    closed_rs = []; att_days=[]; closed_detail=[]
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
    for t in range(s0 if s_start is None else s_start, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1; _cd=(ent,t,hold,float(r))
            if kind == "flat":
                cash *= (1+r-param); closed_rs.append(float(r)); closed_detail.append((ent,t,hold,float(r)))
            else:
                sn = notional*(1+r)*(1-slip); sf = sell_fees(sn, days[t])
                cash = leftover + sn - sf; closed_detail.append(_cd)
            hold = -1; ntr += 1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t)
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                att += 1; att_days.append(t); i = cl[0]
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
                    pend_days=pend_days, closed_rs=closed_rs, att_days=att_days, closed_detail=closed_detail,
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

def run_one_frozen(k, cands, kind, param, delay, Hd=10):
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold=-1; ent=0; exd=0; pend=-1; wait_list=None; wait_day=-1
    notional=0.0; leftover=0.0; eq=np.zeros(e0-s0+1)
    ntr=att=blk=sub=nosub=decide=skip=entries=0; hold_days=pend_days=0; closed_rs=[]; att_days=[]; closed_detail=[]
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
            if kind=="flat": cash*=(1+r-param); closed_rs.append(float(r)); closed_detail.append((ent,t,hold,float(r)))
            else:
                sn=notional*(1+r)*(1-slip); cash=leftover+sn-sell_fees(sn,days[t]); closed_detail.append((ent,t,hold,float(r)))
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
                att+=1; att_days.append(t); wait_list=cl; wait_day=t+delay
        hold_days+=1 if hold>=0 else 0; pend_days+=1 if (pend>=0 or wait_list is not None) else 0
        v=(cash*P[t,hold]/P[ent,hold] if kind=="flat" else leftover+notional*P[t,hold]/P[ent,hold]) if hold>=0 else cash
        eq[t-s0]=v if kind=="flat" else v/float(param[0])
    open_factor=float(P[e0,hold]/P[ent,hold]) if hold>=0 else 1.0
    return eq, dict(ntr=ntr,att=att,blk=blk,sub=sub,nosub=nosub,decide=decide,skip=skip,
                    entries=entries,hold_days=hold_days,pend_days=pend_days,
                    closed_rs=closed_rs,att_days=att_days,closed_detail=closed_detail,open_factor=open_factor,open_at_end=int(hold>=0))

# ---- 2x2 cells: 00 / A(signal stale) / B(entry late) / AB(both) ----
cands_fresh = cands_delay(0)   # mask/gate t-1, entry t
cands_stale = cands_delay(1)   # mask/gate t-2, entry t
CELLS = {}
def run_cell(label, mode):
    for name, kind, param in [("flat", "flat", 0.005),
                              ("lot10000", "real_lot", (10000.0, 0.001)),
                              ("lot100000", "real_lot", (100000.0, 0.001))]:
        curves = np.empty((NSEED, e0-s0+1)); sts = []
        for k in range(NSEED):
            if mode == "00":   eq, st = run_one(k, cands_fresh, kind, param)
            elif mode == "A":  eq, st = run_one(k, cands_stale, kind, param)
            elif mode == "B":  eq, st = run_one_frozen(k, cands_fresh, kind, param, 1)
            elif mode == "AB": eq, st = run_one_frozen(k, cands_stale, kind, param, 1)
            curves[k] = eq; sts.append(st)
        term = curves[:, -1]; md = mdds(curves)
        segs, yrs = seg_year_medians(curves)
        wkly = weekly_from(curves)
        t0 = np.array([tstat(wkly[k]) for k in range(NSEED)])
        te = np.array([tstat(wkly[k]-we) for k in range(NSEED)])
        CELLS[(label, name)] = dict(curves=curves, term=term, sts=sts)
        print(f"CELL {label} {name} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} "
              f"p90={np.percentile(term,90):.4f} min={term.min():.4f} max={term.max():.4f} "
              f"frac_below1={np.mean(term<1):.4f} frac_ge2={np.mean(term>=2):.4f} "
              f"mdd_med={np.median(md):.4f} mdd_worst={md.min():.4f} "
              f"trades_med={np.median([x['ntr'] for x in sts]):.0f} "
              f"entries_med={np.median([x['entries'] for x in sts]):.0f} "
              f"att_med={np.median([x['att'] for x in sts]):.0f} "
              f"blk_med={np.median([x['blk'] for x in sts]):.0f} "
              f"sub_med={np.median([x['sub'] for x in sts]):.0f} "
              f"hold_days_med={np.median([x['hold_days'] for x in sts]):.0f} "
              f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
              f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} nweeks={len(GROUPS)}")
        print(f"SEG {label} {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
              + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)))
        if name == "flat":
            for cost in (0.0025, 0.005, 0.01):
                tc = np.array([np.prod([1+r-cost for r in st["closed_rs"]])*st["open_factor"]
                               if st["closed_rs"] else st["open_factor"] for st in sts])
                CELLS[(label, f"flat{cost}")] = tc
                print(f"FLATTIER {label} cost={cost:.4f} term_med={np.median(tc):.4f} "
                      f"p10={np.percentile(tc,10):.4f} p90={np.percentile(tc,90):.4f}")

for label in ["00", "A", "B", "AB"]:
    run_cell(label, label)

# anchors vs 1778 published medians (flat0.5 / lot10000 / lot100000)
anch = [(CELLS[("00","flat0.005")], 2.3442), (CELLS[("00","lot10000")]["term"], 2.4260),
        (CELLS[("00","lot100000")]["term"], 2.7549),
        (CELLS[("A","flat0.005")], 1.2037), (CELLS[("A","lot10000")]["term"], 1.3439),
        (CELLS[("A","lot100000")]["term"], 1.4307),
        (CELLS[("B","flat0.005")], 1.1983), (CELLS[("B","lot10000")]["term"], 1.2703),
        (CELLS[("B","lot100000")]["term"], 1.3960)]
ok = all(abs(np.median(v)-a) < 0.00005 for v, a in anch) and abs(eqw[-1]-1.3631) < 0.00005
print(f"ANCHOR_ALL match={ok} " + " ".join(f"{np.median(v):.4f}vs{a}" for v, a in anch)
      + f" eqw={eqw[-1]:.4f}vs1.3631")
assert ok, "anchor mismatch vs 1778, stop"

# ---- Shapley decomposition on log terminal, per seed ----
for name in ["flat0.005", "lot10000", "lot100000"]:
    def term_of(label):
        v = CELLS[(label, name)]
        return v if isinstance(v, np.ndarray) else v["term"]
    L = {lab: np.log(term_of(lab)) for lab in ["00", "A", "B", "AB"]}
    phi_sig = 0.5*((L["A"]-L["00"]) + (L["AB"]-L["B"]))
    phi_ent = 0.5*((L["B"]-L["00"]) + (L["AB"]-L["A"]))
    total = L["AB"]-L["00"]
    assert np.allclose(phi_sig+phi_ent, total)
    share_sig = np.where(np.abs(total) > 1e-9, phi_sig/total, np.nan)
    print(f"SHAPLEY {name} logterm_med 00={np.median(L['00']):.4f} A={np.median(L['A']):.4f} "
          f"B={np.median(L['B']):.4f} AB={np.median(L['AB']):.4f} "
          f"dA_med={np.median(L['A']-L['00']):.4f} dB_med={np.median(L['B']-L['00']):.4f} "
          f"dAB_med={np.median(total):.4f} interact_med={np.median(L['AB']-L['A']-L['B']+L['00']):.4f}")
    print(f"SHAPLEY {name} phi_sig_med={np.median(phi_sig):.4f} p10={np.percentile(phi_sig,10):.4f} "
          f"p90={np.percentile(phi_sig,90):.4f} phi_ent_med={np.median(phi_ent):.4f} "
          f"p10={np.percentile(phi_ent,10):.4f} p90={np.percentile(phi_ent,90):.4f} "
          f"share_sig_of_median_phis={np.median(phi_sig)/(np.median(phi_sig)+np.median(phi_ent)):.4f} "
          f"share_sig_perseed_med={np.nanmedian(share_sig):.4f} "
          f"p10={np.nanpercentile(share_sig,10):.4f} p90={np.nanpercentile(share_sig,90):.4f} "
          f"frac_phi_sig_neg={np.mean(phi_sig<0):.4f} frac_phi_ent_neg={np.mean(phi_ent<0):.4f}")
    # each axis alone vs the 1778 delay-1 halving (log scale)
    print(f"ALONE {name} A_alone_logdrop_med={np.median(L['00']-L['A']):.4f} "
          f"B_alone_logdrop_med={np.median(L['00']-L['B']):.4f} "
          f"AB_logdrop_med={np.median(L['00']-L['AB']):.4f} "
          f"paired_ratio_A_med={np.median(np.exp(L['A']-L['00'])):.4f} "
          f"paired_ratio_B_med={np.median(np.exp(L['B']-L['00'])):.4f} "
          f"paired_ratio_AB_med={np.median(np.exp(L['AB']-L['00'])):.4f}")

# ---- pool layer: candidate-set change + forward returns (deterministic) ----
def pool_stats():
    rows = {"fresh": [], "stale": [], "inter": [], "fresh_only": [], "stale_only": []}
    drift = {"missed_1d": [], "tail_1d": [], "fwd10_entry_t": [], "fwd10_entry_t1": [],
             "stale_fwd10_entry_t": [], "stale_fwd10_entry_t1": []}
    nd = dict(both=0, fresh_only_day=0, stale_only_day=0, neither=0)
    jac, ov_share_fresh, ov_share_stale = [], [], []
    for t in range(s0, e0-11):
        f = set(int(i) for i in cands_fresh[t]) if cands_fresh[t] is not None else set()
        s = set(int(i) for i in cands_stale[t]) if cands_stale[t] is not None else set()
        if f and s: nd["both"] += 1
        elif f: nd["fresh_only_day"] += 1
        elif s: nd["stale_only_day"] += 1
        else: nd["neither"] += 1
        if f and s:
            jac.append(len(f & s)/len(f | s))
            ov_share_fresh.append(len(f & s)/len(f)); ov_share_stale.append(len(f & s)/len(s))
        for key, idxs in [("fresh", f), ("stale", s), ("inter", f & s),
                          ("fresh_only", f-s), ("stale_only", s-f)]:
            for i in idxs:
                rows[key].append(np.log(P[t+10, i]/P[t, i]))
        for i in f:
            drift["missed_1d"].append(np.log(P[t+1, i]/P[t, i]))
            drift["tail_1d"].append(np.log(P[t+11, i]/P[t+10, i]))
            drift["fwd10_entry_t"].append(np.log(P[t+10, i]/P[t, i]))
            drift["fwd10_entry_t1"].append(np.log(P[t+11, i]/P[t+1, i]))
        for i in s:
            drift["stale_fwd10_entry_t"].append(np.log(P[t+10, i]/P[t, i]))
            drift["stale_fwd10_entry_t1"].append(np.log(P[t+11, i]/P[t+1, i]))
    print(f"POOL days both={nd['both']} fresh_only_day={nd['fresh_only_day']} "
          f"stale_only_day={nd['stale_only_day']} neither={nd['neither']} "
          f"window_days={e0-11-s0} jaccard_med={np.median(jac):.4f} jaccard_mean={np.mean(jac):.4f} "
          f"overlap_share_of_fresh_med={np.median(ov_share_fresh):.4f} "
          f"overlap_share_of_stale_med={np.median(ov_share_stale):.4f}")
    for key, v in rows.items():
        v = np.array(v)
        print(f"POOL_FWD10 {key} n_cand_days={len(v)} logret_mean={v.mean():.4f} "
              f"logret_med={np.median(v):.4f} ret_mean={np.exp(v).mean()-1:.4f} "
              f"win_frac={np.mean(v>0):.4f}")
    for key, v in drift.items():
        v = np.array(v)
        print(f"DRIFT {key} n_cand_days={len(v)} logret_mean={v.mean():.4f} "
              f"logret_med={np.median(v):.4f} win_frac={np.mean(v>0):.4f}")
    mf = np.mean(drift["fwd10_entry_t"]); ms = np.mean(drift["stale_fwd10_entry_t"])
    mb = np.mean(drift["fwd10_entry_t1"])
    print(f"POOL_DECOMP per_trade_log_mean fresh_entry_t={mf:.4f} stale_entry_t={ms:.4f} "
          f"fresh_entry_t1={mb:.4f} signal_expiry_diff={ms-mf:.4f} entry_drift_diff={mb-mf:.4f} "
          f"missed_day_mean={np.mean(drift['missed_1d']):.4f} tail_day_mean={np.mean(drift['tail_1d']):.4f} "
          f"identity_check={-np.mean(drift['missed_1d'])+np.mean(drift['tail_1d'])-(mb-mf):.6f}")
    return rows, drift
POOL_ROWS, POOL_DRIFT = pool_stats()

print("TRIALS1791 cells=4 configs=12 paths=360 seeds=30 flat_tiers_derived=3/cell pool_layer=deterministic no_search")

# ================= 1795 gap attribution (description only, pre-specified) =================
# Primary flat0.5% (log-additive per trade); lot10000 paired drop as check.
# Axes: A stale pool entry t; B fresh pool entry t+1; AB stale pool entry t+1.
# Pool forward log arrays per candidate-day (recomputed with day ids for weighting):
def pool_arrays():
    # returns dict axis -> (day_array, logfwd_array) ; 00 fresh@t, A stale@t, B fresh@t+1, AB stale@t+1
    out = {k: ([], []) for k in ["00", "A", "B", "AB"]}
    for t in range(s0, e0-11):
        f = [int(i) for i in cands_fresh[t]] if cands_fresh[t] is not None else []
        st = [int(i) for i in cands_stale[t]] if cands_stale[t] is not None else []
        for i in f:
            out["00"][0].append(t); out["00"][1].append(np.log(P[t+10, i]/P[t, i]))
            out["B"][0].append(t); out["B"][1].append(np.log(P[t+11, i]/P[t+1, i]))
        for i in st:
            out["A"][0].append(t); out["A"][1].append(np.log(P[t+10, i]/P[t, i]))
            out["AB"][0].append(t); out["AB"][1].append(np.log(P[t+11, i]/P[t+1, i]))
    return {k: (np.array(v[0]), np.array(v[1])) for k, v in out.items()}
PA = pool_arrays()
# sanity vs 1791 pool means
assert abs(PA["00"][1].mean() - np.mean(POOL_ROWS["fresh"])) < 1e-12
assert abs(PA["A"][1].mean() - np.mean(POOL_ROWS["stale"])) < 1e-12
assert abs(PA["B"][1].mean() - np.mean(POOL_DRIFT["fwd10_entry_t1"])) < 1e-12

def day_weighted_mean(day_arr, val_arr, days_subset=None):
    # equal weight per candidate day (mean within day, then mean over days)
    if days_subset is not None:
        keep = np.isin(day_arr, np.array(sorted(set(days_subset))))
        day_arr, val_arr = day_arr[keep], val_arr[keep]
    if len(val_arr) == 0: return float("nan"), 0
    df = pd.DataFrame({"d": day_arr, "v": val_arr}).groupby("d")["v"].mean()
    return float(df.mean()), int(len(df))

def contributions(label):
    # per-seed list of flat log contributions log(1+r-0.005), +log open_factor if open
    sts = CELLS[(label, "flat")]["sts"]; out = []
    for st in sts:
        c = [float(np.log(1+r-0.005)) for r in st["closed_rs"]]
        if st["open_at_end"]: c.append(float(np.log(st["open_factor"])))
        out.append(np.array(c))
    return out
CONTRIB = {lab: contributions(lab) for lab in ["00", "A", "B", "AB"]}
Lflat = {lab: np.log(CELLS[(lab, "flat0.005")]) for lab in ["00", "A", "B", "AB"]}
for lab in CONTRIB:  # identity: sum contributions == log terminal
    assert np.allclose([c.sum() for c in CONTRIB[lab]], Lflat[lab], atol=1e-9), lab
print("IDENTITY contrib_sum_eq_logterm flat all cells True")

# ================= 1800 phase variance contribution (description only) =================
# Primary: log terminal, flat0.5% (log-additive). lot10000 as check where stated.
def anova2(L, row_name, col_name):
    """Two-way layout, one obs per cell. Returns dict; prints SS shares + variance components."""
    L = np.asarray(L, float); nr, nc = L.shape
    gm = L.mean(); rm = L.mean(axis=1); cm = L.mean(axis=0)
    ss_tot = float(((L-gm)**2).sum())
    ss_r = float(nc*((rm-gm)**2).sum()); ss_c = float(nr*((cm-gm)**2).sum())
    ss_e = ss_tot-ss_r-ss_c
    ms_r = ss_r/(nr-1); ms_c = ss_c/(nc-1); ms_e = ss_e/((nr-1)*(nc-1))
    # random-effects variance components (method of moments, raw, may be <0)
    vc_r = (ms_r-ms_e)/nc; vc_c = (ms_c-ms_e)/nr; vc_e = ms_e
    vc_tot = vc_r+vc_c+vc_e
    out = dict(nr=nr, nc=nc, gm=float(gm), var_tot=float(L.var(ddof=1)), sd_tot=float(L.std(ddof=1)),
               ss_tot=ss_tot, ss_r=ss_r, ss_c=ss_c, ss_e=ss_e,
               share_r=ss_r/ss_tot, share_c=ss_c/ss_tot, share_e=ss_e/ss_tot,
               vc_r=float(vc_r), vc_c=float(vc_c), vc_e=float(vc_e),
               vc_share_r=float(vc_r/vc_tot), vc_share_c=float(vc_c/vc_tot), vc_share_e=float(vc_e/vc_tot),
               row_means=rm, col_means=cm)
    print(f"ANOVA {row_name}x{col_name} shape={nr}x{nc} grand_mean_log={gm:.4f} var_log={out['var_tot']:.4f} sd_log={out['sd_tot']:.4f} "
          f"SS_share_{row_name}={out['share_r']:.4f} SS_share_{col_name}={out['share_c']:.4f} SS_share_interaction_resid={out['share_e']:.4f} "
          f"VC_{row_name}={vc_r:.4f} VC_{col_name}={vc_c:.4f} VC_resid={vc_e:.4f} "
          f"VC_share_{row_name}={out['vc_share_r']:.4f} VC_share_{col_name}={out['vc_share_c']:.4f} VC_share_resid={out['vc_share_e']:.4f}")
    print(f"ANOVA_MEANS {row_name} row_mean_log_min={rm.min():.4f} max={rm.max():.4f} sd_row_means={rm.std(ddof=1):.4f} "
          f"col_mean_log_min={cm.min():.4f} max={cm.max():.4f} sd_col_means={cm.std(ddof=1):.4f}")
    return out

def jackknife_share(L, axis):
    """Leave-one-out (row if axis=0 else col) SS row-share range."""
    vals = []
    for i in range(L.shape[axis]):
        sub = np.delete(L, i, axis=axis)
        gm = sub.mean(); nr, nc = sub.shape
        ss_tot = ((sub-gm)**2).sum(); ss_r = nc*((sub.mean(axis=1)-gm)**2).sum()
        vals.append(ss_r/ss_tot)
    vals = np.array(vals)
    return float(vals.min()), float(np.median(vals)), float(vals.max())

# ---- baseline terminal variance (30 seeds) ----
for name in ["flat0.005", "lot10000", "lot100000"]:
    v = CELLS[("00", name)]; term = v if isinstance(v, np.ndarray) else v["term"]
    L = np.log(term)
    print(f"BASEVAR {name} n=30 term_med={np.median(term):.4f} log_mean={L.mean():.4f} log_var={L.var(ddof=1):.4f} "
          f"log_sd={L.std(ddof=1):.4f} log_p10={np.percentile(L,10):.4f} log_p90={np.percentile(L,90):.4f} "
          f"term_cv={term.std(ddof=1)/term.mean():.4f}")

# ---- (1) start-offset factorial phi=0..10 x seeds 0..29, verbatim engine ----
PHIS = list(range(0, 11))
t_first = min(t for t in range(s0, e0) if cands_fresh[t] is not None)
print(f"OFFSET_BASE first_candidate_day={days[t_first]} offset_from_s0={t_first-s0} "
      f"(embargo s0+phi would be inert before this day; phi is relative to t_first)")
off = {}   # (kind) -> L matrix, att sets, curves/sts for phi>=1 pooled
for kind, param, tag in [("flat", 0.005, "flat"), ("real_lot", (10000.0, 0.001), "lot10000")]:
    Lmat = np.empty((len(PHIS), NSEED)); att_sets = [[None]*NSEED for _ in PHIS]
    pooled_curves, pooled_sts = [], []
    for pi, phi in enumerate(PHIS):
        terms, ntrs = [], []
        for k in range(NSEED):
            eq, st = run_one(k, cands_fresh, kind, param, s_start=t_first+phi)
            eq = eq.copy(); eq[:(t_first+phi)-s0] = 1.0   # cash before shifted start (curve stats only)
            Lmat[pi, k] = np.log(eq[-1]); terms.append(eq[-1]); ntrs.append(st["ntr"])
            att_sets[pi][k] = set(st["att_days"])
            if phi >= 1:
                pooled_curves.append(eq); pooled_sts.append(st)
        print(f"OFFSET {tag} phi={phi} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
              f"p90={np.percentile(terms,90):.4f} log_mean={Lmat[pi].mean():.4f} log_sd={Lmat[pi].std(ddof=1):.4f} "
              f"trades_med={np.median(ntrs):.0f}")
    off[tag] = dict(L=Lmat, att=att_sets, curves=np.array(pooled_curves), sts=pooled_sts)
    # phi=0 must reproduce baseline exactly
    base = CELLS[("00", "flat0.005")] if tag == "flat" else CELLS[("00", "lot10000")]["term"]
    assert np.allclose(np.exp(Lmat[0]), base), tag
    print(f"OFFSET_ANCHOR {tag} phi0_eq_baseline=True")
    a = anova2(Lmat, "phase_phi", "pick_seed")
    lo, md, hi = jackknife_share(Lmat, axis=1)
    print(f"ANOVA_JACK {tag} leave_one_pickseed_out SS_share_phase min={lo:.4f} med={md:.4f} max={hi:.4f}")
    lo, md, hi = jackknife_share(Lmat, axis=0)
    print(f"ANOVA_JACK {tag} leave_one_phi_out SS_share_phase min={lo:.4f} med={md:.4f} max={hi:.4f}")
    # attempt-set overlap vs phi=0 (same pick seed) and across phi pairs
    for pi, phi in enumerate(PHIS[1:], 1):
        jac = [len(att_sets[pi][k] & att_sets[0][k])/len(att_sets[pi][k] | att_sets[0][k]) for k in range(NSEED)]
        print(f"OFFSET_JACCARD {tag} phi={phi}_vs_0 med={np.median(jac):.4f} mean={np.mean(jac):.4f} max={np.max(jac):.4f}")
    # within-phi seed variance vs between-phi (means) variance, plain
    print(f"OFFSET_VARPARTS {tag} mean_within_phi_var={np.mean(Lmat.var(axis=1, ddof=1)):.4f} "
          f"var_of_phi_means={Lmat.mean(axis=1).var(ddof=1):.4f} var_of_seed_means={Lmat.mean(axis=0).var(ddof=1):.4f} "
          f"total_var_pooled330={Lmat.var(ddof=1):.4f}")

# pooled phi=1..10 curve stats for P2 row (flat tiers from flat sts; lot10000 curves)
for tag in ["flat", "lot10000"]:
    cur = off[tag]["curves"]; term = cur[:, -1]; md = mdds(cur)
    segs, yrs = seg_year_medians(cur); wkly = weekly_from(cur)
    t0 = np.array([tstat(wkly[k]) for k in range(len(cur))])
    te = np.array([tstat(wkly[k]-we) for k in range(len(cur))])
    print(f"OFFSET_POOLED {tag} n_paths={len(cur)} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} "
          f"p90={np.percentile(term,90):.4f} min={term.min():.4f} max={term.max():.4f} "
          f"mdd_med={np.median(md):.4f} mdd_worst={md.min():.4f} "
          f"trades_med={np.median([x['ntr'] for x in off[tag]['sts']]):.0f} "
          f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} wk_t_vsEQW_p10={np.percentile(te,10):.3f} nweeks={len(GROUPS)}")
    print(f"OFFSET_POOLED_SEG {tag} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
          + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)))
for cost in (0.0025, 0.005, 0.01):
    tc = np.array([np.prod([1+r-cost for r in st["closed_rs"]])*st["open_factor"]
                   if st["closed_rs"] else st["open_factor"] for st in off["flat"]["sts"]])
    print(f"OFFSET_POOLED_FLATTIER cost={cost:.4f} term_med={np.median(tc):.4f} p10={np.percentile(tc,10):.4f} p90={np.percentile(tc,90):.4f}")

# ---- (2) forced-comb cross: baseline attempt schedules (phase) x pick seeds, flat ----
schedules = [list(st["att_days"]) for st in CELLS[("00", "flat")]["sts"]]
def forced_one(sched, k):
    """Flat0.5%; attempt only on scheduled days; pick rng(k,t) shuffle of fresh pool;
    luS first pick -> substitute rest[0] entered next day if traded&not luS (else skip trade);
    exit ent+10 delayed past dnS/non-traded; attempt during hold skipped. Returns log term, ntr, nskip_busy, nsub."""
    busy_until = -1; L = 0.0; ntr = nskip = nsub = 0
    for t in sched:
        if t < busy_until:
            nskip += 1; continue
        if cands_fresh[t] is None:
            continue
        cl = [int(i) for i in cands_fresh[t]]
        rng = np.random.default_rng((k, t)); rng.shuffle(cl)
        i, ent = cl[0], t
        if luS[t, i]:
            rest = [x for x in cl[1:] if not luS[t, x]]
            if not rest or t+1 >= e0 or not traded[t+1, rest[0]] or luS[t+1, rest[0]]:
                continue
            i, ent = rest[0], t+1; nsub += 1
        exd = ent+10
        while exd < e0 and not (traded[exd, i] and not dnS[exd, i]):
            exd += 1
        if exd >= e0:
            L += float(np.log(P[e0, i]/P[ent, i])); busy_until = e0+1
        else:
            r = P[exd, i]/P[ent, i]-1
            L += float(np.log(1+r-0.005)); ntr += 1; busy_until = exd
    return L, ntr, nskip, nsub

Lf = np.empty((NSEED, NSEED)); ntr_f = np.empty((NSEED, NSEED)); skip_f = np.empty((NSEED, NSEED))
for p in range(NSEED):
    for k in range(NSEED):
        Lf[p, k], ntr_f[p, k], skip_f[p, k], _ = forced_one(schedules[p], k)
_jac=[len(set(schedules[a])&set(schedules[b]))/len(set(schedules[a])|set(schedules[b]))
      for a in range(NSEED) for b in range(a+1,NSEED)]
print(f"SCHEDULE_JACCARD baseline_seed_pairs med={np.median(_jac):.4f} mean={np.mean(_jac):.4f} min={np.min(_jac):.4f} max={np.max(_jac):.4f}")
diag_diff = np.diag(Lf) - Lflat["00"]
print(f"FORCED_DIAG log_diff_vs_baseline med={np.median(diag_diff):.4f} mean={diag_diff.mean():.4f} "
      f"min={diag_diff.min():.4f} max={diag_diff.max():.4f} frac_abs_lt_0.01={np.mean(np.abs(diag_diff)<0.01):.4f} "
      f"ntr_med={np.median(ntr_f):.0f} skip_busy_med={np.median(skip_f):.0f} skip_busy_max={skip_f.max():.0f}")
a_f = anova2(Lf, "phase_schedule", "pick_seed")
lo, md, hi = jackknife_share(Lf, axis=1)
print(f"ANOVA_JACK forced leave_one_pickseed_out SS_share_phase min={lo:.4f} med={md:.4f} max={hi:.4f}")
lo, md, hi = jackknife_share(Lf, axis=0)
print(f"ANOVA_JACK forced leave_one_schedule_out SS_share_phase min={lo:.4f} med={md:.4f} max={hi:.4f}")
print(f"FORCED_VARPARTS mean_within_schedule_var={np.mean(Lf.var(axis=1, ddof=1)):.4f} "
      f"var_of_schedule_means={Lf.mean(axis=1).var(ddof=1):.4f} var_of_pick_means={Lf.mean(axis=0).var(ddof=1):.4f} "
      f"total_var_pooled900={Lf.var(ddof=1):.4f} term_med_pooled={np.median(np.exp(Lf)):.4f}")

# ---- (3) baseline: log terminal vs attempt-day pool quality (phase quality) ----
_day, _val = PA["00"]
pool_day_mean = pd.DataFrame({"d": _day, "v": _val}).groupby("d")["v"].mean().to_dict()
X, Y, NN = [], [], []
for k, st in enumerate(CELLS[("00", "flat")]["sts"]):
    xs = [pool_day_mean[t] for t in st["att_days"] if t in pool_day_mean]
    X.append(float(np.sum(xs))); NN.append(len(xs)); Y.append(float(Lflat["00"][k]))
X, Y, NN = np.array(X), np.array(Y), np.array(NN)
slope, intercept, r_val, p_val, se = stats.linregress(X, Y)
print(f"REG_ATTDAY n=30 att_days_in_poolwindow_med={np.median(NN):.0f} X_sum_poolmean_mean={X.mean():.4f} X_sd={X.std(ddof=1):.4f} "
      f"Y_logterm_sd={Y.std(ddof=1):.4f} corr={r_val:.4f} R2={r_val**2:.4f} slope={slope:.4f} intercept={intercept:.4f} p={p_val:.4f}")
# per-trade version: X/n vs Y/n (removes trade-count channel)
slope2, intercept2, r2, p2, se2 = stats.linregress(X/NN, Y/NN)
print(f"REG_ATTDAY_PERTRADE corr={r2:.4f} R2={r2**2:.4f} slope={slope2:.4f} p={p2:.4f} "
      f"X_pertrade_sd={(X/NN).std(ddof=1):.5f} Y_pertrade_sd={(Y/NN).std(ddof=1):.5f}")
# pick residual: realized gross sum minus pool-quality sum
G = np.array([float(np.sum(np.log(1+np.array(st["closed_rs"])))) +
              (float(np.log(st["open_factor"])) if st["open_at_end"] else 0.0)
              for st in CELLS[("00", "flat")]["sts"]])
pick_resid = G - X
print(f"PICKRESID gross_sum_sd={G.std(ddof=1):.4f} poolquality_sum_sd={X.std(ddof=1):.4f} pick_resid_sd={pick_resid.std(ddof=1):.4f} "
      f"var_gross={G.var(ddof=1):.4f} var_poolquality={X.var(ddof=1):.4f} var_pickresid={pick_resid.var(ddof=1):.4f} "
      f"cov_pool_pick={np.cov(X, pick_resid, ddof=1)[0,1]:.4f} corr_pool_pick={np.corrcoef(X, pick_resid)[0,1]:.4f} "
      f"share_var_poolquality_of_gross={X.var(ddof=1)/G.var(ddof=1):.4f} share_var_pickresid_of_gross={pick_resid.var(ddof=1)/G.var(ddof=1):.4f}")


# ---- (4) persistent phase: whole baseline comb shifted delta=0..10 trading days ----
# att day rolled forward to next candidate day if pool empty that day; dedupe; pick rng(k,t).
def roll_fwd(t):
    while t < e0 and cands_fresh[t] is None:
        t += 1
    return t
DELTAS = list(range(0, 11))
Ls = np.empty((len(DELTAS), NSEED)); ntr_s = np.empty_like(Ls); jac_s = {d: [] for d in DELTAS}
roll_dist = {d: [] for d in DELTAS}
for di, delta in enumerate(DELTAS):
    for k in range(NSEED):
        att, seen = [], set()
        for t in schedules[k]:
            rt = roll_fwd(t+delta); roll_dist[delta].append(rt-(t+delta))
            if rt < e0 and rt not in seen:
                att.append(rt); seen.add(rt)
        jac_s[delta].append(len(seen & set(schedules[k]))/len(seen | set(schedules[k])))
        Ls[di, k], ntr_s[di, k], _, _ = forced_one(att, k)
    print(f"SHIFT delta={delta} term_med={np.median(np.exp(Ls[di])):.4f} log_mean={Ls[di].mean():.4f} "
          f"log_sd={Ls[di].std(ddof=1):.4f} trades_med={np.median(ntr_s[di]):.0f} "
          f"att_jaccard_vs_delta0_med={np.median(jac_s[delta]):.4f} roll_fwd_med={np.median(roll_dist[delta]):.0f} "
          f"roll_fwd_mean={np.mean(roll_dist[delta]):.2f}")
assert np.allclose(Ls[0], np.diag(Lf))
print("SHIFT_ANCHOR delta0_eq_forced_diag=True")
a_s = anova2(Ls, "phase_shift_delta", "pick_seed")
lo, md, hi = jackknife_share(Ls, axis=1)
print(f"ANOVA_JACK shift leave_one_pickseed_out SS_share_phase min={lo:.4f} med={md:.4f} max={hi:.4f}")
lo, md, hi = jackknife_share(Ls, axis=0)
print(f"ANOVA_JACK shift leave_one_delta_out SS_share_phase min={lo:.4f} med={md:.4f} max={hi:.4f}")
print(f"SHIFT_VARPARTS mean_within_delta_var={np.mean(Ls.var(axis=1, ddof=1)):.4f} "
      f"var_of_delta_means={Ls.mean(axis=1).var(ddof=1):.4f} var_of_pick_means={Ls.mean(axis=0).var(ddof=1):.4f} "
      f"total_var_pooled330={Ls.var(ddof=1):.4f}")


for tag_, Lsub, nsub in [("forced900", Lf, ntr_f), ("shift_delta1_10", Ls[1:], ntr_s[1:])]:
    tt=np.exp(Lsub)
    print(f"POOLED_FLAT {tag_} n_paths={tt.size} term_med={np.median(tt):.4f} p10={np.percentile(tt,10):.4f} "
          f"p90={np.percentile(tt,90):.4f} min={tt.min():.4f} max={tt.max():.4f} trades_med={np.median(nsub):.0f} "
          f"log_mean={Lsub.mean():.4f} log_sd={Lsub.std(ddof=1):.4f}")
print("TRIALS1800 offset_phi=0..10x30seedsx2kinds forced=30schedulesx30seeds_flat reg=n30 shift_delta=0..10x30seeds_flat "
      "anova_prespecified jackknife_leave_one_out no_search prior_cumulative=unverified")
print(f"ELAPSED {time.time()-T_START:.1f}s")
