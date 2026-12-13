"""1775: top5 (1773 caliber) yearly+monthly return distribution and max consecutive losing months. Only 62-single NAV rerun here (1765 engine verbatim head, anchors must match); other 4 lines cited from existing TODO entries, unverified, printed as CITED1775. Description only, no passing verdict."""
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

# ---------- anchors + full-universe slip01 (1655/1660 caliber) ----------
mret_f, above_f, elig_f, mask_f = half_setup(None)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")
cands_f = cold_cands(mask_f, elig_f, above_f)
cands_r = cold_cands(elig_f, elig_f, above_f)
anchor_ok = True
for cost, must in [(0.0025, 2.9899), (0.005, 2.3442), (0.01, 1.4380)]:
    cur, sts, _ = run_cell(cands_f, "flat", cost)
    o = report(f"ANCHOR_FULL flat{cost}", cur, mret_f, sts)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_flat{cost} med={o['med']:.4f} must={must:.4f} match={ok}")
strat_curves = {}
for prin, must in [(10000.0, 2.4260), (100000.0, 2.7549)]:
    tag = f"slip01_lot_{int(prin)}"
    cur, sts, fees = run_cell(cands_f, "real_lot", (prin, 0.001))
    o = report(tag, cur, mret_f, sts); fee_report(tag, fees)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_{tag} med={o['med']:.4f} must={must:.4f} match={ok}")
    strat_curves[int(prin)] = (cur, sts)
    rcur, rsts, rfees = run_cell(cands_r, "real_lot", (prin, 0.001))
    rand = report(f"rand_slip01_lot_{int(prin)}", rcur, mret_f, rsts)
    fee_report(f"rand_slip01_lot_{int(prin)}", rfees)
    print(f"RAND_INCR principal={int(prin)} incr={o['med']-rand['med']:.4f} "
          f"ratio={o['med']/rand['med']:.4f} strat_med={o['med']:.4f} rand_med={rand['med']:.4f}")
print(f"ANCHOR_ALL match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; monthly NOT read"); raise SystemExit(1)

# ---------- 1775: monthly/yearly distribution from rerun NAV (62 single only) ----------
print("DEF1775 month_factor(seed,mo)=NAV(last trading day of mo)/NAV(last trading day of prev mo), first mo 2021-01 base=1.0 (window starts 2021-01-04, partial month); year_factor analogous (2026=Jan-Nov); losing month=factor<1 strictly, flat=factor==1 breaks losing streak; nonpos streak=factor<=1 sensitivity; pooled=30 seeds x 71 months (seeds share mask/gate, not independent)")
months1775=sorted({x[:7] for x in dts})
midx1775={mo:[i for i,x in enumerate(dts) if x[:7]==mo] for mo in months1775}
print(f"MONTHS1775 n={len(months1775)} first={months1775[0]} last={months1775[-1]} ndays_first={len(midx1775[months1775[0]])} ndays_last={len(midx1775[months1775[-1]])}")
def period_factors(cur, keys, idxmap):
    out=np.zeros((len(cur),len(keys)))
    for j,k in enumerate(keys):
        idx=idxmap[k]; base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur))
        out[:,j]=cur[:,idx[-1]]/base
    return out
def streaks(row, thresh_le=False):
    best=cur_=0; best_end=-1
    for j,v in enumerate(row):
        bad=(v<=1.0) if thresh_le else (v<1.0)
        cur_=cur_+1 if bad else 0
        if cur_>best: best=cur_; best_end=j
    return best,best_end
for prin in (10000,100000):
    cur,sts=strat_curves[prin]
    mf=period_factors(cur,months1775,midx1775)
    years=[str(y) for y in range(2021,2027)]
    yidx={y:[i for i,x in enumerate(dts) if x[:4]==y] for y in years}
    yf=period_factors(cur,years,yidx)
    # checks
    prod_m=np.prod(mf,axis=1); prod_y=np.prod(yf,axis=1)
    print(f"CHECK1775 principal={prin} prod_monthly_vs_terminal_maxerr={np.max(np.abs(prod_m-cur[:,-1])):.3e} prod_yearly_vs_terminal_maxerr={np.max(np.abs(prod_y-cur[:,-1])):.3e}")
    for j,y in enumerate(years):
        v=yf[:,j]
        print(f"YEAR1775 principal={prin} year={y} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} frac_lt1={(v<1).mean():.4f} nmonths={sum(1 for m in months1775 if m[:4]==y)}")
    pooled=mf.ravel()
    print(f"MONTHDIST1775 principal={prin} pooled_n={len(pooled)} med={np.median(pooled):.4f} mean={pooled.mean():.4f} p5={np.percentile(pooled,5):.4f} p10={np.percentile(pooled,10):.4f} p25={np.percentile(pooled,25):.4f} p75={np.percentile(pooled,75):.4f} p90={np.percentile(pooled,90):.4f} p95={np.percentile(pooled,95):.4f} min={pooled.min():.4f} max={pooled.max():.4f} frac_lt1={(pooled<1).mean():.4f} frac_eq1={(pooled==1).mean():.4f} frac_gt1={(pooled>1).mean():.4f} frac_le090={(pooled<=0.90).mean():.4f} frac_ge110={(pooled>=1.10).mean():.4f}")
    # per-seed neg count / streaks
    negcnt=(mf<1).sum(1); flatcnt=(mf==1).sum(1)
    st=[streaks(mf[k]) for k in range(30)]; stlen=np.array([s[0] for s in st],float)
    stnp=np.array([streaks(mf[k],True)[0] for k in range(30)],float)
    from collections import Counter
    print(f"SEEDMONTH1775 principal={prin} neg_months_per_seed med={np.median(negcnt):.0f} range={negcnt.min()}-{negcnt.max()} mean={negcnt.mean():.2f} flat_months med={np.median(flatcnt):.0f} range={flatcnt.min()}-{flatcnt.max()} maxconsec_losing med={np.median(stlen):.0f} mean={stlen.mean():.2f} range={int(stlen.min())}-{int(stlen.max())} dist={sorted(Counter(stlen.astype(int)).items())} maxconsec_nonpos med={np.median(stnp):.0f} range={int(stnp.min())}-{int(stnp.max())}")
    # worst streak detail (max len; tie lowest cum factor)
    cand=[]
    for k in range(30):
        L,end=st[k]; cum=float(np.prod(mf[k,end-L+1:end+1])) if L else 1.0
        cand.append((L,cum,k,end))
    cand_sorted=sorted(cand,key=lambda x:(-x[0],x[1]))
    for L,cum,k,end in cand_sorted[:3]:
        print(f"WORSTSTREAK1775 principal={prin} seed={k} len={L} months={months1775[end-L+1]}..{months1775[end]} cum_factor={cum:.4f} monthly={[round(float(x),4) for x in mf[k,end-L+1:end+1]]}")
    # median-across-seeds monthly series: its own streak + extremes
    med_m=np.median(mf,axis=0)
    L,end=streaks(med_m)
    print(f"MEDSERIES1775 principal={prin} neg_months_of_median={(med_m<1).sum()}/71 flat={(med_m==1).sum()} maxconsec_losing_median_series={L} months={months1775[end-L+1]}..{months1775[end]} cum={float(np.prod(med_m[end-L+1:end+1])):.4f}")
    order=np.argsort(med_m)
    print(f"WORSTMONTHS1775 principal={prin} "+" ".join(f"{months1775[j]}:med={med_m[j]:.4f},p10={np.percentile(mf[:,j],10):.4f},p90={np.percentile(mf[:,j],90):.4f},frac_lt1={(mf[:,j]<1).mean():.2f}" for j in order[:8]))
    print(f"BESTMONTHS1775 principal={prin} "+" ".join(f"{months1775[j]}:med={med_m[j]:.4f},p10={np.percentile(mf[:,j],10):.4f},p90={np.percentile(mf[:,j],90):.4f},frac_lt1={(mf[:,j]<1).mean():.2f}" for j in order[-8:][::-1]))
    # per calendar year monthly neg share (median series + pooled)
    for y in years:
        js=[j for j,m in enumerate(months1775) if m[:4]==y]
        sub=mf[:,js]
        print(f"YEARMONTH1775 principal={prin} year={y} pooled_frac_lt1={(sub<1).mean():.4f} pooled_med={np.median(sub):.4f} median_series_neg={int((med_m[js]<1).sum())}/{len(js)} worst_med_month={months1775[js[int(np.argmin(med_m[js]))]]}:{med_m[js].min():.4f} best_med_month={months1775[js[int(np.argmax(med_m[js]))]]}:{med_m[js].max():.4f}")
    # calendar month-of-year descriptive
    for mm in range(1,13):
        js=[j for j,m in enumerate(months1775) if int(m[5:7])==mm]
        sub=mf[:,js]
        print(f"CALMONTH1775 principal={prin} mm={mm:02d} n_years={len(js)} pooled_med={np.median(sub):.4f} pooled_frac_lt1={(sub<1).mean():.4f}")
    # full median monthly series compact by year
    for y in years:
        js=[j for j,m in enumerate(months1775) if m[:4]==y]
        print(f"MEDMONTHLY1775 principal={prin} year={y} "+" ".join(f"{months1775[j][5:7]}={med_m[j]:.4f}" for j in js))
# cited other lines (NOT rerun, unverified; sources are HELPER_TODO entries as in 1773 caliber)
print("CITED1775 W4 yearly_766=1.5208/1.2967/1.3429/1.1454/1.3436/0.9424(2026 Jan-Nov) anchor3.7996; monthly_926 maxconsec_losing_median=3mo worst_seed=6mo cum=-41.51% underwater_median=303td 30/30 not recovered at end; unverified_not_rerun")
print("CITED1775 62_8slot anchor2.1868(1629) halves1636 odd1.8486 even2.1979 seg_odd1.1332/1.6363 seg_even1.2594/1.7319 yr2026_odd0.9487; fresh_yearly1635(not continuous NAV) 2022=1.2012 2023=1.0171 2024=1.1963 2025=1.5483 2026=1.0263 splice2024-26=1.8989; monthly_and_maxconsec=unverified_no_cited_value")
print("CITED1775 panic anchor_frozen2.0441 alt1054=2.2082; yearly_restart1117 2022-25_all_gt1 2026=0.9139; alt2026_1229=0.9284; best_trades_concentrated2024/2022(1054); monthly_and_maxconsec=unverified_no_cited_value")
print("CITED1775 cold_panic_combo anchor1553=1.8793 mdd=-14.91% wk_t=1.448; yearly_monthly_maxconsec_for_1553caliber=unverified_no_cited_value; different_caliber1134 two_leg=2.2019 mdd=-22.86% seg1.3356/1.6348 yearly_5pos1neg(which_year_not_in_TODO_line) NOT same caliber as 1553")
print("NOTE1775 description only; 62single rerun anchors above must match 1655/1765; other 4 lines cited unverified, calibers differ (1773), no NAV rerun locally; no passing verdict (292)")
print("DONE")
