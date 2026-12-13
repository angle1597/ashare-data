"""1795 delay-drop gap attribution (extends 1791; engine mechanics verbatim).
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

def run_one(k, cands, kind, param, Hd=10):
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
    for t in range(s0, e0+1):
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

rng_boot = np.random.default_rng(1795)
for axis in ["A", "B", "AB"]:
    D = Lflat["00"] - Lflat[axis]                     # paired per-seed log drop
    n00 = np.array([len(c) for c in CONTRIB["00"]], float)
    nx = np.array([len(c) for c in CONTRIB[axis]], float)
    C00 = np.concatenate(CONTRIB["00"]).mean(); Cx = np.concatenate(CONTRIB[axis]).mean()
    # gross (pre-cost) pooled engine per-trade log mean
    def gross_mean(lab):
        rs = [r for st in CELLS[(lab, "flat")]["sts"] for r in st["closed_rs"]]
        return float(np.mean(np.log(1+np.array(rs)))), len(rs)
    G00, _ = gross_mean("00"); Gx, _ = gross_mean(axis)
    pool00 = PA["00"][1].mean(); poolx = PA[axis][1].mean()
    dw00, ndw00 = day_weighted_mean(*PA["00"]); dwx, ndwx = day_weighted_mean(*PA[axis])
    # attempt-day day-weighted: mean over seeds of day-weighted pool mean on that seed's attempt days
    def att_dw(lab_pool, lab_engine):
        vals = []
        for st in CELLS[(lab_engine, "flat")]["sts"]:
            v, _ = day_weighted_mean(PA[lab_pool][0], PA[lab_pool][1], st["att_days"])
            vals.append(v)
        return float(np.mean(vals))
    att00 = att_dw("00", "00"); attx = att_dw(axis, axis)
    Nx = nx.mean(); N00 = n00.mean()
    P0 = Nx*(pool00-poolx)          # candidate-day pooled pool prediction
    P1 = Nx*(dw00-dwx)              # day-weighted
    P2 = Nx*(att00-attx)            # attempt-day (occupancy timing) day-weighted
    Pgross = Nx*(G00-Gx)            # engine realized gross per-trade
    Pnet = Nx*(C00-Cx)              # engine realized net-of-flat-cost per-trade
    count_eff = (N00-Nx)*C00        # occupancy/count (path) effect, exact Oaxaca
    Dmean, Dmed = float(D.mean()), float(np.median(D))
    # exactness: count_eff + Pnet == Dmean (pooled-mean identity, open pseudo-trade in n)
    assert abs(count_eff + Pnet - Dmean) < 1e-9, (axis, count_eff+Pnet, Dmean)
    print(f"BRIDGE {axis} D_med={Dmed:.4f} D_mean={Dmean:.4f} pool_pred_candday={P0:.4f} "
          f"dayweight_step={P1-P0:+.4f} attemptday_step={P2-P1:+.4f} pick_subst_exit_step={Pgross-P2:+.4f} "
          f"cost_open_step={Pnet-Pgross:+.4f} count_occupancy_step={count_eff:+.4f} "
          f"median_minus_mean_step={Dmed-Dmean:+.4f} "
          f"sum_check={P0+(P1-P0)+(P2-P1)+(Pgross-P2)+(Pnet-Pgross)+count_eff+(Dmed-Dmean):.4f}")
    print(f"BRIDGE_RAW {axis} N00_mean={N00:.2f} Nx_mean={Nx:.2f} pool00={pool00:.5f} poolx={poolx:.5f} "
          f"dw00={dw00:.5f} dwx={dwx:.5f} att00={att00:.5f} attx={attx:.5f} "
          f"G00={G00:.5f} Gx={Gx:.5f} C00={C00:.5f} Cx={Cx:.5f} ndays_dw00={ndw00} ndays_dwx={ndwx}")
    # shares of D_med (descriptive; steps can be negative)
    print(f"BRIDGE_SHARE {axis} pool_pred/Dmed={P0/Dmed:.4f} gap=Dmed-pool_pred={Dmed-P0:.4f} "
          f"attempt_pick_cost_steps={(Pgross-P1):+.4f} count={count_eff:+.4f} med_mean={Dmed-Dmean:+.4f}")
    # seed noise on paired D
    boot = np.median(D[rng_boot.integers(0, len(D), size=(10000, len(D)))], axis=1)
    print(f"SEEDNOISE {axis} D_mean={Dmean:.4f} D_med={Dmed:.4f} D_sd={D.std(ddof=1):.4f} "
          f"D_p10={np.percentile(D,10):.4f} D_p90={np.percentile(D,90):.4f} frac_D_pos={np.mean(D>0):.4f} "
          f"boot_med_p025={np.percentile(boot,2.5):.4f} boot_med_p975={np.percentile(boot,97.5):.4f} "
          f"boot_med_sd={boot.std(ddof=1):.4f} seeds0_14_med={np.median(D[:15]):.4f} seeds15_29_med={np.median(D[15:]):.4f} "
          f"unpaired_med_diff={np.median(Lflat['00'])-np.median(Lflat[axis]):.4f} "
          f"corr_L00_Lx={np.corrcoef(Lflat['00'], Lflat[axis])[0,1]:.4f} "
          f"sd_L00={Lflat['00'].std(ddof=1):.4f} sd_Lx={Lflat[axis].std(ddof=1):.4f}")
    # lot10000 check
    Dlot = np.log(CELLS[("00", "lot10000")]["term"]) - np.log(CELLS[(axis, "lot10000")]["term"])
    print(f"SEEDNOISE_LOT10000 {axis} D_med={np.median(Dlot):.4f} D_mean={Dlot.mean():.4f} D_sd={Dlot.std(ddof=1):.4f} frac_pos={np.mean(Dlot>0):.4f}")

# ---- right tail: pool layer ----
for lab in ["00", "A", "B", "AB"]:
    v = PA[lab][1]; srt = np.sort(v)[::-1]
    for q in [0.01, 0.05, 0.10]:
        k = max(1, int(round(q*len(v))))
        print(f"POOLTAIL {lab} top{int(q*100)}pct n={k} thresh_log={srt[k-1]:.4f} "
              f"tail_mean={srt[:k].mean():.4f} tail_contrib_to_mean={srt[:k].sum()/len(v):.5f} "
              f"trimmed_mean_excl_top={srt[k:].mean():.5f}")
    print(f"POOLTAIL {lab} mean={v.mean():.5f} med={np.median(v):.4f} p90={np.percentile(v,90):.4f} "
          f"p95={np.percentile(v,95):.4f} p99={np.percentile(v,99):.4f} "
          f"frac_gt20pct={np.mean(v>np.log(1.2)):.4f} frac_gt50pct={np.mean(v>np.log(1.5)):.4f} "
          f"frac_lt_minus20pct={np.mean(v<np.log(0.8)):.4f}")
for axis in ["A", "B", "AB"]:
    for q in [0.01, 0.05, 0.10]:
        def trimmed(lab):
            v = np.sort(PA[lab][1])[::-1]; k = max(1, int(round(q*len(v))))
            return v[k:].mean(), v[:k].sum()/len(v)
        t00, c00 = trimmed("00"); tx, cx = trimmed(axis)
        print(f"POOLTAIL_DIFF {axis} top{int(q*100)}pct mean_diff={PA['00'][1].mean()-PA[axis][1].mean():.5f} "
              f"tail_contrib_diff={c00-cx:.5f} trimmed_mean_diff={t00-tx:.5f}")

# ---- right tail: per-seed engine trades (flat contributions) ----
for lab in ["00", "A", "B", "AB"]:
    for q in [1, 3, 5]:
        top = np.array([np.sort(c)[::-1][:q].sum() for c in CONTRIB[lab]])
        pos = np.array([c[c > 0].sum() for c in CONTRIB[lab]])
        print(f"TRADETAIL {lab} top{q} contrib_med={np.median(top):.4f} p10={np.percentile(top,10):.4f} "
              f"p90={np.percentile(top,90):.4f} share_of_pos_med={np.median(top/np.maximum(pos,1e-9)):.4f} "
              f"L_med={np.median(Lflat[lab]):.4f}")
    pooled = np.concatenate(CONTRIB[lab])
    print(f"TRADETAIL {lab} pooled n={len(pooled)} mean={pooled.mean():.5f} med={np.median(pooled):.4f} "
          f"p90={np.percentile(pooled,90):.4f} p95={np.percentile(pooled,95):.4f} "
          f"frac_gt20pct={np.mean(pooled>np.log(1.2)):.4f} frac_gt50pct={np.mean(pooled>np.log(1.5)):.4f}")
for axis in ["A", "B", "AB"]:
    D = Lflat["00"] - Lflat[axis]
    for q in [1, 3, 5]:
        def trimmed_L(lab):
            return np.array([c.sum()-np.sort(c)[::-1][:q].sum() for c in CONTRIB[lab]])
        Dt = trimmed_L("00") - trimmed_L(axis)
        print(f"TRADETAIL_DROP {axis} remove_top{q}_each D_med={np.median(Dt):.4f} D_mean={Dt.mean():.4f} "
              f"vs_full_D_med={np.median(D):.4f} shrink_med={np.median(D)-np.median(Dt):+.4f}")
    for cap in [np.log(1.2), np.log(1.5)]:
        def wins_L(lab):
            return np.array([np.minimum(c, cap).sum() for c in CONTRIB[lab]])
        Dw = wins_L("00") - wins_L(axis)
        print(f"TRADETAIL_DROP {axis} winsor_cap={np.exp(cap)-1:.2f} D_med={np.median(Dw):.4f} D_mean={Dw.mean():.4f} "
              f"shrink_med={np.median(D)-np.median(Dw):+.4f}")

# ---- path amplification in levels / Jensen (seed-level right tail) ----
for lab in ["00", "A", "B", "AB"]:
    term = CELLS[(lab, "flat0.005")]
    print(f"LEVEL {lab} term_mean={term.mean():.4f} term_med={np.median(term):.4f} "
          f"log_mean_term={np.log(term.mean()):.4f} mean_log_term={np.log(term).mean():.4f} "
          f"jensen_gap={np.log(term.mean())-np.log(term).mean():.4f} "
          f"top3_seed_share_of_mean={np.sort(term)[::-1][:3].sum()/term.sum():.4f}")
# occupancy timing detail: attempt days vs candidate days
for lab in ["00", "A", "B", "AB"]:
    att_n = [len(st["att_days"]) for st in CELLS[(lab, "flat")]["sts"]]
    cand_days = int((PA[lab][0] != -1).sum() and len(np.unique(PA[lab][0])))
    print(f"OCCUPANCY {lab} att_days_med={np.median(att_n):.0f} cand_days_poolwindow={cand_days} "
          f"hold_days_med={np.median([st['hold_days'] for st in CELLS[(lab,'flat')]['sts']]):.0f} "
          f"pend_days_med={np.median([st['pend_days'] for st in CELLS[(lab,'flat')]['sts']]):.0f} "
          f"trades_med={np.median([st['ntr'] for st in CELLS[(lab,'flat')]['sts']]):.0f}")

# ---- cross: pool effect vs attempt-day-set (occupancy comb) effect ----
def att_dw2(lab_pool, lab_engine):
    vals=[]
    for st in CELLS[(lab_engine,"flat")]["sts"]:
        v,_=day_weighted_mean(PA[lab_pool][0],PA[lab_pool][1],st["att_days"]); vals.append(v)
    return float(np.mean(vals))
for axis in ["A","B","AB"]:
    Nx=np.mean([len(c) for c in CONTRIB[axis]])
    M00_00=att_dw2("00","00"); Mx_00=att_dw2(axis,"00"); M00_x=att_dw2("00",axis); Mx_x=att_dw2(axis,axis)
    pool_eff=0.5*((M00_00-Mx_00)+(M00_x-Mx_x)); dayset_eff=0.5*((M00_00-M00_x)+(Mx_00-Mx_x))
    assert abs(pool_eff+dayset_eff-(M00_00-Mx_x))<1e-12
    # attempt-day set overlap (seed0 and mean jaccard over seeds)
    jac=[]
    for k in range(NSEED):
        a=set(CELLS[("00","flat")]["sts"][k]["att_days"]); b=set(CELLS[(axis,"flat")]["sts"][k]["att_days"])
        jac.append(len(a&b)/len(a|b) if a|b else np.nan)
    print(f"CROSS {axis} M00_on00days={M00_00:.5f} Mx_on00days={Mx_00:.5f} M00_onxdays={M00_x:.5f} Mx_onxdays={Mx_x:.5f} "
          f"pool_eff_pertrade={pool_eff:.5f} dayset_eff_pertrade={dayset_eff:.5f} "
          f"pool_eff_xNx={Nx*pool_eff:+.4f} dayset_eff_xNx={Nx*dayset_eff:+.4f} att_jaccard_med={np.median(jac):.4f}")
# pool size buckets (fresh pool): why day-weighted >> candidate-day mean
_day,_val=PA["00"]
_sz=pd.Series(_day).value_counts()
print(f"POOLSIZE fresh days={len(_sz)} size_med={_sz.median():.0f} size_mean={_sz.mean():.2f} size_p90={_sz.quantile(0.9):.0f} size_max={_sz.max()}")
_df=pd.DataFrame({"d":_day,"v":_val}); _g=_df.groupby("d")["v"].agg(["mean","size"])
for lo,hi in [(1,1),(2,3),(4,6),(7,12),(13,10**9)]:
    sub=_g[(_g["size"]>=lo)&(_g["size"]<=hi)]
    if len(sub): print(f"POOLSIZE fresh size{lo}-{hi if hi<10**8 else '+'} days={len(sub)} daymean_of_poolmean={sub['mean'].mean():.5f} candday_mean={(_df[_df['d'].isin(sub.index)]['v']).mean():.5f}")
for lab in ["00","A","B","AB"]:
    att_sz=[]
    for st in CELLS[(lab,"flat")]["sts"]:
        att_sz += [len(cands_fresh[t]) if lab in ("00","B") and cands_fresh[t] is not None else (len(cands_stale[t]) if cands_stale[t] is not None else 0) for t in st["att_days"]]
    print(f"POOLSIZE {lab} attempt_pool_size_med={np.median(att_sz):.0f} mean={np.mean(att_sz):.2f}")

print("TRIALS1795 axes=3(A/B/AB) bridge_steps=7_prespecified tail_q=[1,3,5] caps=[20pct,50pct] "
      "pool_tail=[1,5,10pct] boot=10000_seed_resample no_search prior_cumulative=unverified")

print(f"ELAPSED {time.time()-T_START:.1f}s")
