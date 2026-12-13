"""1773 top5 extra per-side slip 0.1/0.3/0.5% stress. Engine/stats verbatim from 1765_task/run.py lines2-256 (1655 caliber). 62single rerun exact incl odd/even halves; other 4 calibrated estimates from cited existing points, unverified. No passing verdict (292)."""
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
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
last_digit = np.array([int(s[-1]) for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"SPLIT odd_lastdigit_main={int((main & (last_digit % 2 == 1)).sum())} "
      f"even_lastdigit_main={int((main & (last_digit % 2 == 0)).sum())}")

# ---------- shared features (1645/1650 verbatim) ----------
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
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)

def half_setup(half_mask):
    """1645 verbatim: all half-local. half_mask=None => full universe."""
    hm = np.ones(N, bool) if half_mask is None else half_mask
    m = main & hm & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma
    elig = elig_b & hm
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    return mret, above, elig, mask

def cold_cands(mask_, elig_, above_):
    cands = [None]*T
    for t in range(s0, e0):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def buy_fees(notional, day):
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, notional*0.00025) + notional*tr
def sell_fees(sn, day):
    stamp = 0.001 if day < "2023-08-28" else 0.0005
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, sn*0.00025) + sn*(stamp+tr)

def run_one(k, cands, kind, param, seed_off=0, Hd=10):
    """K=1 engine: 1645 selection/pend/exit + 1650 accounting.
    kind='flat' param=roundtrip cost; kind='real_lot' param=(principal, slip).
    Curve normalized to start 1. rng(seed_off+k, t) shuffle, take first."""
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold = -1; ent = 0; exd = 0; pend = -1
    entry_dates = []; exit_dates = []
    notional = 0.0; leftover = 0.0; buyfee = 0.0
    eq = np.zeros(e0-s0+1); fees = []
    day_overnight = np.zeros(e0-s0+1, bool); day_entry = np.zeros(e0-s0+1, bool); day_endhold = np.zeros(e0-s0+1, bool)
    day_ov_ent = np.full(e0-s0+1, -1, int); day_ov_sym = np.full(e0-s0+1, -1, int)
    trades = []; cur_trade = -1
    ntr = att = blk = sub = nosub = decide = skip = skip_noprice = entries = 0
    hold_days = pend_days = 0
    def try_buy(i, t, via_pend=False):
        nonlocal decide, skip, skip_noprice, hold, ent, exd
        nonlocal notional, leftover, buyfee, entries, cur_trade
        decide += 1
        if kind == "flat":
            hold = i; ent = t; exd = t+Hd; entries += 1; entry_dates.append(days[t]); day_entry[t-s0] = True
            trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend))); cur_trade = len(trades)-1
            return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0):
            skip += 1; skip_noprice += 1; return False
        sh = int(cash // (100*px*(1+slip)))
        while sh > 0 and sh*100*px*(1+slip) + buy_fees(sh*100*px*(1+slip), days[t]) > cash: sh -= 1
        if sh == 0:
            skip += 1; return False
        notional = sh*100*px  # base notional (return engine)
        buyfee = buy_fees(notional*(1+slip), days[t])
        leftover = cash - notional*(1+slip) - buyfee
        hold = i; ent = t; exd = t+Hd; entries += 1; entry_dates.append(days[t]); day_entry[t-s0] = True
        trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend),
                           cash_before=float(cash), lots=int(sh), entry_px_raw=float(px),
                           notional=float(notional), leftover=float(leftover),
                           buyfee=float(buyfee), buy_slip_amt=float(notional*slip))); cur_trade = len(trades)-1
        return True
    for t in range(s0, e0+1):
        day_overnight[t-s0] = hold >= 0
        if hold >= 0:
            day_ov_ent[t-s0] = ent; day_ov_sym[t-s0] = hold
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1
            if kind == "flat":
                cash *= (1+r-param)
            else:
                sn_gross = notional*(1+r); sn = sn_gross*(1-slip); sf = sell_fees(sn, days[t])
                fees.append((notional, (buyfee+sf+slip*notional+slip*sn_gross)/notional,
                             notional*(1+slip)*0.00025 < 5.0, sn*0.00025 < 5.0,
                             notional/cash if cash > 0 else np.nan, RAW[ent, hold]))
                cash = leftover + sn - sf
                if cur_trade >= 0:
                    _pos_prev = notional*P[t-1, hold]/P[ent, hold]
                    trades[cur_trade].update(
                        sell_gross=float(sn_gross), sell_sn=float(sn), sellfee=float(sf),
                        sell_slip_amt=float(sn_gross*slip), pos_prev=float(_pos_prev),
                        nav_prev=float(leftover+_pos_prev), cash_after=float(cash),
                        cum_r_to_exit=float(r))
            hold = -1; ntr += 1; exit_dates.append(days[t])
            if cur_trade >= 0: trades[cur_trade]["ex"] = int(t); cur_trade = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t, via_pend=True)
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k+seed_off, t)); rng.shuffle(cl)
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
        day_endhold[t-s0] = hold >= 0
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                    decide=decide, skip=skip, skip_noprice=skip_noprice,
                    entries=entries, hold_days=hold_days, pend_days=pend_days,
                    entry_dates=entry_dates, exit_dates=exit_dates,
                    day_overnight=day_overnight, day_entry=day_entry,
                    day_endhold=day_endhold, day_ov_ent=day_ov_ent,
                    day_ov_sym=day_ov_sym, trades=trades), fees

def run_cell(cands, kind, param, seed_off=0):
    curves, sts, allfees = [], [], []
    for k in range(30):
        eq, st, fees = run_one(k, cands, kind, param, seed_off=seed_off)
        curves.append(eq); sts.append(st); allfees += fees
    return np.array(curves), sts, allfees

# ---------- stats (1645 verbatim definitions) ----------
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS = wk_groups()
def weekly_from(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def seg_medians(cur):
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

def report(name, curves, mret_, sts):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    eqw = np.cumprod(1+mret_[s0:e0+1]); we = weekly_from(eqw[None, :])[0]
    w = weekly_from(curves)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    segs, yrs = seg_medians(curves)
    out = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
               p90=float(np.percentile(fin, 90)), mn=float(fin.min()), mx=float(fin.max()),
               frac_below1=float((fin < 1).mean()), frac_ge2=float((fin >= 2).mean()),
               mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
               segs=segs, yrs=yrs, eqw_term=float(eqw[-1]),
               eqw_mdd=float((np.concatenate([[1.0], eqw]) /
                              np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min()),
               t_eqw_med=float(np.median(te)), t_eqw_p10=float(np.percentile(te, 10)),
               t_eqw_p90=float(np.percentile(te, 90)), t0_med=float(np.median(t0)),
               nwk=len(GROUPS))
    print(f"{name} med={out['med']:.4f} p10={out['p10']:.4f} p90={out['p90']:.4f} "
          f"min={out['mn']:.4f} max={out['mx']:.4f} frac_below1={out['frac_below1']:.4f} "
          f"frac_ge2={out['frac_ge2']:.4f} mdd_med={out['mdd_med']:.4f} mdd_worst={out['mdd_worst']:.4f} "
          f"trades_med={np.median([x['ntr'] for x in sts]):.0f} "
          f"wk_t_vs0_med={out['t0_med']:.3f} wk_t_vsEQW_med={out['t_eqw_med']:.3f} "
          f"wk_t_vsEQW_p10={out['t_eqw_p10']:.3f} wk_t_vsEQW_p90={out['t_eqw_p90']:.3f} nweeks={out['nwk']}")
    print(f"SEG {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
          + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)))
    print(f"EQW_LOCAL {name} terminal={out['eqw_term']:.4f} mdd={out['eqw_mdd']:.4f}")
    print(f"FUNNEL {name} att_med={np.median([x['att'] for x in sts]):.0f} "
          f"blk_med={np.median([x['blk'] for x in sts]):.0f} sub_med={np.median([x['sub'] for x in sts]):.0f} "
          f"nosub_med={np.median([x['nosub'] for x in sts]):.0f} "
          f"decide_med={np.median([x['decide'] for x in sts]):.0f} "
          f"skip_med={np.median([x['skip'] for x in sts]):.0f} "
          f"skip_range={min(x['skip'] for x in sts)}-{max(x['skip'] for x in sts)} "
          f"skip_noprice_med={np.median([x['skip_noprice'] for x in sts]):.0f} "
          f"skiprate_pooled={sum(x['skip'] for x in sts)/max(sum(x['decide'] for x in sts),1):.4f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} "
          f"trades_med={np.median([x['ntr'] for x in sts]):.0f} "
          f"hold_days_med={np.median([x['hold_days'] for x in sts]):.0f} "
          f"pend_days_med={np.median([x['pend_days'] for x in sts]):.0f}")
    return out

def fee_report(name, fees):
    if not fees:
        print(f"FEE {name} n_pooled=0"); return
    f = np.array(fees, dtype=float)
    print(f"FEE {name} n_pooled={len(f)} notional_med={np.median(f[:,0]):.1f} "
          f"p10={np.percentile(f[:,0],10):.1f} p90={np.percentile(f[:,0],90):.1f} "
          f"eff_med={np.median(f[:,1]):.6f} eff_p10={np.percentile(f[:,1],10):.6f} "
          f"eff_p90={np.percentile(f[:,1],90):.6f} eff_mean={f[:,1].mean():.6f} "
          f"gt05_share={(f[:,1]>0.005).mean():.4f} buybind={f[:,2].mean():.4f} "
          f"sellbind={f[:,3].mean():.4f} invested_frac_med={np.median(f[:,4]):.4f} "
          f"invested_p10={np.percentile(f[:,4],10):.4f} "
          f"entry_px_med={np.median(f[:,5]):.2f} entry_px_p90={np.percentile(f[:,5],90):.2f}")


# ---------- 1774 main: capacity = slots * share * amount quantile ----------
print("DEF1774 capacity: position per slot <= share p in {1,3,5}% of that stock amount; binding amount per trade = min(entry-day amt, exit-day amt) yuan (AMTBS, amt/(V*raw)~100 verified); cap_total(slots,p,q)=slots*p*quantile_q(binding). q=p10 conservative (90% trades absorb), q=median typical. Top5 caliber per 1773: 62single/W4/62-8slot/panic/cold+panic. 62single exact rerun trades; 8slot=candidate-pool proxy; W4/panic=reconstructed signals proxy, fills unverified; combo=50/50 sleeves 2*min. Descriptive only, no passing verdict.")
def cap_report(name, bind, slots, extra=""):
    b = np.array([x for x in bind if np.isfinite(x) and x > 0], float)
    qs = {q: float(np.percentile(b, q)) for q in (10, 25, 50, 75)}
    print(f"CAP {name} n={len(b)} slots={slots} bind_amt_wan p10={qs[10]/1e4:.0f} p25={qs[25]/1e4:.0f} med={qs[50]/1e4:.0f} p75={qs[75]/1e4:.0f} {extra}")
    for q in (10, 50):
        caps = [slots*p*qs[q]/1e4 for p in (0.01, 0.03, 0.05)]
        print(f"CAP {name} q=q{q} cap_total_wan share1%={caps[0]:.1f} share3%={caps[1]:.1f} share5%={caps[2]:.1f} cap_per_slot_wan_1%={caps[0]/slots:.1f}")
    return qs

mret_f, above_f, elig_f, mask_f = half_setup(None)
cands_f = cold_cands(mask_f, elig_f, above_f)
cur, sts, _ = run_cell(cands_f, "flat", 0.005)
o = report("ANCHOR_FULL flat0.005", cur, mret_f, sts)
print(f"ANCHOR_CHECK flat0.005 med={o['med']:.4f} must=2.3442 match={abs(o['med']-2.3442)<0.00005}")
assert abs(o['med']-2.3442) < 0.00005
# 62 single exact trades pooled 30 seeds
ent_amt, bind62, amt20_62 = [], [], []
for st in sts:
    for tr in st["trades"]:
        if tr["ex"] < 0: continue
        ent_amt.append(AMTBS[tr["ent"], tr["sym"]])
        bind62.append(min(AMTBS[tr["ent"], tr["sym"]], AMTBS[tr["ex"], tr["sym"]]))
        amt20_62.append(amt_raw[tr["ent"]-1, tr["sym"]]*100)
q62 = cap_report("62single_exact", bind62, 1, f"trades_pooled30seeds entry_amt_wan_med={np.median(ent_amt)/1e4:.0f} amt20_wan_med={np.median(amt20_62)/1e4:.0f} amt20_wan_p10={np.percentile(amt20_62,10)/1e4:.0f}")
# 62 candidate pool proxy for 8slot (all mask candidates on entry days, exit t+10)
bind_cand = []
for t in range(s0, min(e0, T-11)):
    if cands_f[t] is None: continue
    for i in cands_f[t]:
        bind_cand.append(min(AMTBS[t, i], AMTBS[t+10, i]))
q8 = cap_report("62_8slot_candpool_proxy", bind_cand, 8, "per-slot dist=candidate pool, fills unverified")
# W4 reconstruction
lo60 = np.full_like(C, np.nan); lo60[59:] = np.nanmin(sw(Lf, 60, axis=0), axis=2)
pos60 = (Cf-lo60)/(hi60-lo60)
gap = np.full_like(C, np.nan); gap[1:] = O[1:]/Cf[:-1]-1
sig = np.zeros_like(luS)
sig[3:] = luS[2:-1] & ~luS[1:-2] & ~luS[:-3] & (pos60[2:-1] <= 0.5) & (gap[3:] <= -0.03) & (gap[3:] >= -0.04)
sig &= main & ~ISST & np.isfinite(RAW) & (RAW >= 3) & traded
bind_w4, ent_w4 = [], []
for t in range(s0, min(e0, T-2)):
    for i in np.where(sig[t])[0]:
        ent_w4.append(AMTBS[t, i]); bind_w4.append(min(AMTBS[t, i], AMTBS[t+1, i]))
qw4 = cap_report("W4_recon", bind_w4, 1, f"signals={len(bind_w4)} entry_amt_wan_med={np.median(ent_w4)/1e4:.0f} NOTE auction-entry capacity vs full-day amt unverified, cap is upper bound")
# panic proxy: dn>=50 main-board trigger, entry next day, elig main nonST raw>=3, exit +10d, 3 slots
dncnt = (dnS & main).sum(1)
trig = [t for t in range(s0, e0-11) if dncnt[t] >= 50]
bind_pan, bind_pan_cold = [], []
for t in trig:
    e = t+1
    idx = np.where(main & ~ISST[e] & np.isfinite(RAW[e]) & (RAW[e] >= 3) & traded[e] & (AMTBS[e] > 0))[0]
    bind_pan += [min(AMTBS[e, i], AMTBS[e+10, i]) for i in idx]
    if cands_f[e] is not None:
        bind_pan_cold += [min(AMTBS[e, i], AMTBS[e+10, i]) for i in cands_f[e]]
qpan = cap_report("panic_proxy_eligpool", bind_pan, 3, f"trig_days={len(trig)} stock_picks_unverified entry=trig+1 assumed")
if bind_pan_cold:
    cap_report("panic_alt_coldcands", bind_pan_cold, 3, "cold-mask candidates on panic entry days only")
# two-line combo 50/50: cold sleeve=8slot total, panic sleeve=3slot total
for q in (10, 50):
    for p in (0.01, 0.03, 0.05):
        cold_cap = 8*p*q8[q]/1e4; pan_cap = 3*p*qpan[q]/1e4
        print(f"CAP cold_panic_combo q=q{q} share={p*100:.0f}% cold_sleeve_wan={cold_cap:.1f} panic_sleeve_wan={pan_cap:.1f} total_50_50_wan={2*min(cold_cap,pan_cap):.1f} binding={'cold' if cold_cap<pan_cap else 'panic'}")
print("NOTE1774 amounts are full-day traded amount; intraday/auction executable share unverified (W4 open-auction especially); exit-day amount binding included via min(entry,exit); 8slot/panic/combo fills unverified proxies; descriptive only, no passing verdict, no split-half claim")
print("DONE")
