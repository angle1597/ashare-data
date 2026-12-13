"""1776 top5 (per 1773) correlation vs mainboard equal-weight + monthly alpha t after excluding big-market months. Engine/stats verbatim from 1773_task/run.py (1655 caliber). Only 62single rerun exact from daily NAV (30 seeds, slip0.1% prin10k/100k + odd/even halves + flat cost anchors); other 4 lines have no local daily NAV, correlation/alpha NOT computed, cited weekly-t only, unverified. Descriptive only, no passing verdict (292)."""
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



# ---------- 1776 main ----------
print("DEF1776 top5 per 1773: W4(3.7996,761) / 62single(slip0.1 2.4260/2.7549,1655) / 62-8slot-fullcorr(2.1868,1629) / panic(2.0441 frozen P1) / cold+panic(1.8793,1553). EQW = full mainboard equal-weight daily mean Rc (main&traded&~bad, 1773 mret caliber, terminal 1.3631; other calibers e.g. 1329 1.4140 differ, not used). Corr = Pearson of strategy vs EQW returns (daily/weekly/monthly), per seed, median/p10/p90 over 30 seeds. Monthly alpha = OLS intercept in r_strat_m = alpha + beta*r_eqw_m + eps (71 calendar months 2021-01..2026-11, classic OLS SE, no HAC). Big-market month PRIMARY def: |EQW monthly return|>=5% excluded; sensitivities |.|>=8%, up-only >=+5%, down-only <=-5% all reported, none selected. Other 4 lines: no rerun, corr/alpha unverified.")
mret_f, above_f, elig_f, mask_f = half_setup(None)
cands_f = cold_cands(mask_f, elig_f, above_f)
eqw_daily = mret_f[s0+1:e0+1]                      # aligned to curve[1:]/curve[:-1]
eqw_curve = np.cumprod(1+mret_f[s0:e0+1])
eqw_wk = weekly_from(eqw_curve[None,:])[0]
MONTHS = sorted(set(x[:7] for x in dts))
MIDX = [[i for i,x in enumerate(dts) if x[:7]==mo] for mo in MONTHS]
def monthly_from(curves):
    out=[]
    for k in range(len(curves)):
        row=[]
        for idx in MIDX:
            base = curves[k][idx[0]-1] if idx[0]>0 else 1.0
            row.append(curves[k][idx[-1]]/base-1)
        out.append(row)
    return np.array(out)
eqw_m = monthly_from(eqw_curve[None,:])[0]
print(f"EQW1776 terminal={eqw_curve[-1]:.4f} ndays={len(dts)} nweeks={len(GROUPS)} nmonths={len(MONTHS)} eqw_month_mean={eqw_m.mean():.4f} sd={eqw_m.std(ddof=1):.4f} min={eqw_m.min():.4f}({MONTHS[int(np.argmin(eqw_m))]}) max={eqw_m.max():.4f}({MONTHS[int(np.argmax(eqw_m))]})")
for nm,sel in [("abs>=5%",np.abs(eqw_m)>=0.05),("abs>=8%",np.abs(eqw_m)>=0.08),
               ("up>=+5%",eqw_m>=0.05),("down<=-5%",eqw_m<=-0.05)]:
    print(f"BIGMONTH1776 {nm} n_excluded={int(sel.sum())}/{len(MONTHS)} months={','.join(MONTHS[i] for i in np.where(sel)[0])}")
def ols_alpha(y,x):
    X=np.column_stack([np.ones(len(x)),x]); b,*_=np.linalg.lstsq(X,y,rcond=None)
    resid=y-X@b; n=len(x); s2=(resid@resid)/(n-2)
    cov=s2*np.linalg.inv(X.T@X); se=np.sqrt(np.diag(cov))
    return b[0],b[1],b[0]/se[0],b[1]/se[1]
def summ(vals):
    v=np.array(vals); return float(np.median(v)),float(np.percentile(v,10)),float(np.percentile(v,90))
def corr_alpha(name,curves):
    dret=curves[:,1:]/curves[:,:-1]-1
    wk=weekly_from(curves); mo=monthly_from(curves)
    cd=[np.corrcoef(dret[k],eqw_daily)[0,1] for k in range(len(curves))]
    cw=[np.corrcoef(wk[k],eqw_wk)[0,1] for k in range(len(curves))]
    cm=[np.corrcoef(mo[k],eqw_m)[0,1] for k in range(len(curves))]
    bd=[np.polyfit(eqw_daily,dret[k],1)[0] for k in range(len(curves))]
    print(f"CORR1776 {name} daily_med={summ(cd)[0]:.4f} p10={summ(cd)[1]:.4f} p90={summ(cd)[2]:.4f} weekly_med={summ(cw)[0]:.4f} p10={summ(cw)[1]:.4f} p90={summ(cw)[2]:.4f} monthly_med={summ(cm)[0]:.4f} p10={summ(cm)[1]:.4f} p90={summ(cm)[2]:.4f} beta_daily_med={summ(bd)[0]:.4f} ndays_ret={dret.shape[1]} nweeks={wk.shape[1]} nmonths={mo.shape[1]}")
    for nm,keep in [("all71",np.ones(len(MONTHS),bool)),
                    ("excl_abs5",np.abs(eqw_m)<0.05),
                    ("excl_abs8",np.abs(eqw_m)<0.08),
                    ("excl_up5",eqw_m<0.05),
                    ("excl_down5",eqw_m>-0.05)]:
        A=[];B=[];TA=[];EX=[];TEX=[]
        for k in range(len(curves)):
            a,b,ta,tb=ols_alpha(mo[k][keep],eqw_m[keep]); A.append(a);B.append(b);TA.append(ta)
            ex=mo[k][keep]-eqw_m[keep]; EX.append(ex.mean())
            TEX.append(stats.ttest_1samp(ex,0).statistic)
        print(f"ALPHA1776 {name} {nm} nmonths={int(keep.sum())} alpha_m_med={summ(A)[0]:.4f} p10={summ(A)[1]:.4f} p90={summ(A)[2]:.4f} alpha_t_med={summ(TA)[0]:.3f} p10={summ(TA)[1]:.3f} p90={summ(TA)[2]:.3f} beta_m_med={summ(B)[0]:.4f} excess_m_med={summ(EX)[0]:.4f} excess_t_med={summ(TEX)[0]:.3f} excess_t_p10={summ(TEX)[1]:.3f}")
    up=eqw_m>0
    print(f"UPDOWN1776 {name} eqw_up_months={int(up.sum())} strat_m_mean_up_med={np.median(mo[:,up].mean(1)):.4f} eqw_m_mean_up={eqw_m[up].mean():.4f} eqw_down_months={int((~up).sum())} strat_m_mean_down_med={np.median(mo[:,~up].mean(1)):.4f} eqw_m_mean_down={eqw_m[~up].mean():.4f}")
    return mo
# anchors (flat cost columns for P2)
anchor_ok=True
for cost,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)]:
    cur,sts,_=run_cell(cands_f,"flat",cost); o=report(f"ANCHOR_FULL flat{cost}",cur,mret_f,sts)
    ok=abs(o["med"]-must)<0.00005; anchor_ok&=ok
    print(f"ANCHOR_CHECK flat{cost} med={o['med']:.4f} must={must:.4f} match={ok}")
    if cost==0.005: corr_alpha("62single_full_flat0.5pct",cur)
print(f"ANCHOR_ALL match={anchor_ok}"); assert anchor_ok
print(f"FUNNEL1776 full elig_med={np.median(elig_f[s0:e0].sum(1)):.0f} mask_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate={int(above_f[s0:e0].sum())}/{e0-s0}")
for prin in [10000.0,100000.0]:
    cur,sts,fees=run_cell(cands_f,"real_lot",(prin,0.001))
    o=report(f"R1776 62single_full_slip0.1pct_prin{int(prin)}",cur,mret_f,sts)
    fee_report(f"62single_full_slip0.1pct_prin{int(prin)}",fees)
    corr_alpha(f"62single_full_slip0.1pct_prin{int(prin)}",cur)
for label,hm,must in [("odd",last_digit%2==1,2.2633),("even",last_digit%2==0,1.8616)]:
    mret_h,above_h,elig_h,mask_h=half_setup(hm); cands_h=cold_cands(mask_h,elig_h,above_h)
    print(f"FUNNEL1776 {label} elig_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_med={np.median(mask_h[s0:e0].sum(1)):.0f} gate={int(above_h[s0:e0].sum())}/{e0-s0} (corr/alpha vs FULL mainboard EQW, wk_t in report() also vs full EQW, differs from 1773 half-local EQW)")
    cur,sts,fees=run_cell(cands_h,"real_lot",(10000.0,0.001))
    o=report(f"R1776 62single_{label}_slip0.1pct_prin10000",cur,mret_f,sts)
    print(f"ANCHOR1776 {label} med={o['med']:.4f} must={must:.4f} match={abs(o['med']-must)<0.00015}")
    corr_alpha(f"62single_{label}_slip0.1pct_prin10000",cur)
print("CITE1776 other4 NOT rerun (no local daily NAV): W4 wk_t unverified (1773 P2); 62-8slot wk_t~1.0 (1636, via 1773); panic wk_t unverified, random-increment p=0.0749 (1050, via 1773); cold+panic wk_t=1.448 (1553, via 1773). Their corr vs EQW and monthly alpha t: unverified, not estimated.")
print("NOTE1776 descriptive only; alpha t is in-sample OLS intercept t over 71/46 months, seeds are random-pick resamples not independent strategies; no passing verdict, no threshold selected (all big-month defs reported).")
print("DONE")
