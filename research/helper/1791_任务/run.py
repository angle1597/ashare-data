"""1791 delay-cause decomposition of 1778 delay-1 halving (62 single-ticket, 1765/1778 engine verbatim mechanics).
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
pool_stats()

print("TRIALS cells=4(00/A/B/AB) configs=12 paths=360 seeds=30 flat_tiers_derived=3/cell "
      "pool_layer=deterministic_no_seed no_search prior_cumulative=unverified")
print(f"ELAPSED {time.time()-T_START:.1f}s")
