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


# ---------- 1773 main ----------
print("DEF1773 top5 by existing anchors: W4(3.7996,761) / 62single(slip0.1 2.4260/2.7549,1655/1660) / 62-8slot-fullcorr(2.1868,1629; halves1636) / panic(2.0441 frozen P1; 2.2082 in 1054 diff caliber) / cold+panic(1.8793,1553). Extra slip = per-side s in {0.1,0.3,0.5}% on top of each line existing cost caliber. 62single rerun exact (real fees+lot, 1655 engine); other 4 = calibrated log-linear estimates from cited existing slip points / trade counts, NOT reruns, unverified.")
# anchors first
mret_f, above_f, elig_f, mask_f = half_setup(None)
cands_f = cold_cands(mask_f, elig_f, above_f)
anchor_ok=True
for cost,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)]:
    cur,sts,_=run_cell(cands_f,"flat",cost); o=report(f"ANCHOR_FULL flat{cost}",cur,mret_f,sts)
    ok=abs(o["med"]-must)<0.00005; anchor_ok&=ok
    print(f"ANCHOR_CHECK flat{cost} med={o['med']:.4f} must={must:.4f} match={ok}")
print(f"ANCHOR_ALL match={anchor_ok}")
assert anchor_ok, "anchor mismatch stop"
results={}
for label,hm in [("full",None),("odd",last_digit%2==1),("even",last_digit%2==0)]:
    if label=="full": mret,above,elig,mask,cands=mret_f,above_f,elig_f,mask_f,cands_f
    else:
        mret,above,elig,mask=half_setup(hm); cands=cold_cands(mask,elig,above)
    print(f"FUNNEL1773 {label} elig_med={np.median(elig[s0:e0].sum(1)):.0f} mask_med={np.median(mask[s0:e0].sum(1)):.0f} gate={int(above[s0:e0].sum())}/{e0-s0}")
    for slip in [0.001,0.002,0.003,0.005]:
        for prin in [10000.0,100000.0]:
            cur,sts,fees=run_cell(cands,"real_lot",(prin,slip))
            o=report(f"R1773 62single_{label}_slip{slip*100:.1f}pct_prin{int(prin)}",cur,mret,sts)
            fee_report(f"62single_{label}_slip{slip*100:.1f}pct_prin{int(prin)}",fees)
            results[(label,slip,int(prin))]=o
# anchor checks vs 1655/1660/1661
checks=[(("full",0.001,10000),2.4260),(("full",0.001,100000),2.7549),
        (("full",0.002,10000),1.9305),(("full",0.002,100000),2.2613),
        (("odd",0.001,10000),2.2633),(("odd",0.001,100000),2.4006),
        (("even",0.001,10000),1.8616),(("even",0.001,100000),1.8718)]
for k,must in checks:
    print(f"ANCHOR1773 {k} med={results[k]['med']:.4f} must={must:.4f} match={abs(results[k]['med']-must)<0.00015}")
for slip in [0.001,0.003,0.005]:
    for prin in [10000,100000]:
        o=results[("full",slip,prin)]; oo=results[("odd",slip,prin)]; oe=results[("even",slip,prin)]
        print(f"SUM1773_62single slip={slip*100:.1f}% prin={prin} full_med={o['med']:.4f} p10={o['p10']:.4f} mdd={o['mdd_med']:.4f} seg={o['segs'][0]:.4f}/{o['segs'][1]:.4f} odd_med={oo['med']:.4f} odd_seg={oo['segs'][0]:.4f}/{oo['segs'][1]:.4f} even_med={oe['med']:.4f} even_seg={oe['segs'][0]:.4f}/{oe['segs'][1]:.4f} both_halves_ge2={oo['med']>=2 and oe['med']>=2} both_seg_gt1={min(oo['segs']+oe['segs'])>1}")
# ---- calibrated estimates for other 4 (NOT reruns) ----
import math
print("EST1773 method: log-linear drag ln(term_s/term_0)=-K*s, K calibrated per line; estimates unverified, no split-half, no passing verdict")
# W4: 761 double-side slip 0.2%->2.1648, 0.5%->0.9315 on base 3.7996 (incl 0.5% cost)
K_w4_a=-math.log(2.1648/3.7996)/0.002; K_w4_b=-math.log(0.9315/3.7996)/0.005
print(f"EST1773 W4 base=3.7996 K_from_0.2={K_w4_a:.1f} K_from_0.5={K_w4_b:.1f} (761 points; K diff = path/lot nonlinearity)")
for s in [0.001,0.003,0.005]:
    lo=3.7996*math.exp(-max(K_w4_a,K_w4_b)*s); hi=3.7996*math.exp(-min(K_w4_a,K_w4_b)*s)
    print(f"EST1773 W4 slip={s*100:.1f}% term_range={lo:.4f}-{hi:.4f} exact761_at_0.5=0.9315")
# 62 8slot: 294 buy-side-only slip on old base 2.535: 0.3->1.973,0.5->1.670,1.0->1.105. Per-side K from buy-only: ln ratio=-K_buy*s; double-side K=2*K_buy approx. Apply to full-corr base 2.1868 (1629).
for s,r in [(0.003,1.973),(0.005,1.670),(0.01,1.105)]:
    print(f"EST1773 62_8slot294 buyonly slip={s*100:.1f}% ratio={r/2.535:.4f} K_buy={-math.log(r/2.535)/s:.1f}")
K8=2*(-math.log(1.973/2.535)/0.003)  # use 0.3 point, closest to grid
K8b=2*(-math.log(1.670/2.535)/0.005)
print(f"EST1773 62_8slot base_fullcorr=2.1868 K_double_from294_0.3={K8:.1f} K_from294_0.5={K8b:.1f}")
for s in [0.001,0.003,0.005]:
    print(f"EST1773 62_8slot slip={s*100:.1f}% term_range={2.1868*math.exp(-max(K8,K8b)*s):.4f}-{2.1868*math.exp(-min(K8,K8b)*s):.4f}")
# panic: 120 closed trades (1244), 3 slots => log drag approx sum_trades (1/3)*(2s)=80*s ; base frozen 2.0441
Kp=80.0
print(f"EST1773 panic base=2.0441 K=80 (120 closed/3 slots x2 sides,1244; weight path unverified)")
for s in [0.001,0.003,0.005]:
    print(f"EST1773 panic slip={s*100:.1f}% term_est={2.0441*math.exp(-Kp*s):.4f}")
# cold+panic 1553 base 1.8793, 50/50 sleeves: K approx mean(K8,Kp)
Kc=(K8+Kp)/2; Kcb=(K8b+Kp)/2
print(f"EST1773 cold_panic base=1.8793 K_range={min(Kc,Kcb):.1f}-{max(Kc,Kcb):.1f} (mean of leg Ks, sleeve weights approx)")
for s in [0.001,0.003,0.005]:
    print(f"EST1773 cold_panic slip={s*100:.1f}% term_range={1.8793*math.exp(-max(Kc,Kcb)*s):.4f}-{1.8793*math.exp(-min(Kc,Kcb)*s):.4f}")
print("NOTE1773 only 62single rerun exact; W4/8slot/panic/combo estimates from cited points, unverified; real slip unverified; no line claimed passing (292: estimates have no split-half; 62single halves even<2 at 0.1% and odd seg<1 at 0.2% per 1661); downgrade all to observation under >=0.3% extra slip")
print("DONE")
