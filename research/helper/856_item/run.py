#!/usr/bin/env python3
"""856 T+1与涨跌停限制:各主线策略被拒成交比例及对终值影响(纸面,不下单,零新参).
三腿:冷门62版D+门(93引擎)/W4首板次日低开96-97%(841引擎)/恐慌腿冻结版(11 panic-only,3槽持10日).
强行按收盘价成交与W4同日卖(T+1作废)均为不可执行口径,只量限制影响,不可实盘.
面板 cache_full5_v2+bs_aligned_v2(1500x3446,止2026-12-08);入场窗2021-01-04..2026-11-30;成本0.25/0.5/1%三档.
"""
import os, warnings, hashlib, json
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    print(f'MANIFEST {f} sha256={hashlib.sha256(open(f"{BASE}/{f}","rb").read()).hexdigest()}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool); AMTbs = b['amt'].astype(float)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} 12-10/12-11=未核实(面板止12-08)')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
valid = np.isfinite(C) & ~bad
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
LU = valid & (R >= 0.095); LD = valid & (R <= -0.095)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t] & np.isfinite(x[t]))[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20, elig) > 0.6) & (pct(off60, elig) <= 0.2) & (pct(amt20, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60, 1e-12)
csV = np.cumsum(np.where(valid, V, 0.), axis=0); cnA = np.cumsum(valid.astype(float), axis=0)
V5 = np.full_like(C, np.nan); V60 = np.full_like(C, np.nan)
V5[5:] = (csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5], 1)
V60[60:] = (csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60], 1)
vr = V5/V60
nDN = (LD & ~ISST & valid).sum(1)
# 退市定义(写死): 面板内最后有价日 < 2026-11-30 且之后无价(由最后有价日定义自动满足)
last_px = np.array([np.max(np.where(np.isfinite(C[:, i]))[0]) if np.isfinite(C[:, i]).any() else -1 for i in range(N)])
DELIST = (last_px >= 0) & (last_px < E)
NEVER = last_px < 0
print(f'DELIST_DEF last_finite_close<{days[E]} n_delist={int(DELIST.sum())}/{N} '
      f'last_px_range={days[int(last_px[DELIST].min())]}..{days[int(last_px[DELIST].max())]} '
      f'n_never_priced_in_panel={int(NEVER.sum())} n_last_in_[E,T-1)={int(((last_px>=E)&(last_px<T-1)).sum())} '
      f'n_alive_at_panel_end={int((last_px==T-1).sum())}')

def summ(fin, mdd, curves, trades_list, a, e):
    out = {}
    out['med'] = [round(float(np.median(fin[:, c])), 4) for c in range(3)]
    out['p10'] = round(float(np.percentile(fin[:, 1], 10)), 4); out['p90'] = round(float(np.percentile(fin[:, 1], 90)), 4)
    out['mdd_med'] = round(float(np.median(mdd[:, 1])), 4)
    out['ntr_med'] = float(np.median([len(t) for t in trades_list]))
    med_curve = np.median(curves[:, :, 1], axis=0); dts = days[a:e+1]
    yr = {}
    for y in range(2021, 2027):
        idx = [k for k, x in enumerate(dts) if x[:4] == str(y)]
        if idx: yr[y] = round(float(med_curve[idx[-1]]/(med_curve[max(idx[0]-1, 0)] if y > 2021 else 1.0)-1), 4)
    out['yr_medcurve'] = yr
    wk_last = {}
    for k, ds in enumerate(dts):
        iso = pd.Timestamp(ds).isocalendar(); wk_last[(iso[0], iso[1])] = k
    wk = np.array(sorted(wk_last.values()))
    ex = np.diff(np.log(np.maximum(med_curve[wk], 1e-12))) - np.diff(np.log(lvl[a+wk]))
    tt = stats.ttest_1samp(ex, 0)
    out['weekly'] = dict(n=int(len(ex)), mean_excess_log=round(float(ex.mean()), 5),
                         t=round(float(tt.statistic), 4), p=round(float(tt.pvalue), 4))
    return out

def cold_run(a=S, e=E, nsim=30, exclude=None, force=False):
    """62版D+门(93引擎): gate above[t](入场日), mask[t-1], t收盘买跳过封涨停/停牌/不elig, 8槽持10日, 跌停封死/停牌顺延.
    force=True(不可执行): 候选不剔封涨停/停牌/不elig, 按Cf/P强行成交, exd日强行卖."""
    cands = [None]*T; rej = dict(cand=0, lu=0, susp=0, notelig=0, buyable=0, gate_days=0, cand_days=0)
    for t in range(a, e):
        if not above[t]: continue
        rej['gate_days'] += 1
        base_idx = np.where(mask[t-1])[0]
        if exclude is not None: base_idx = np.array([i for i in base_idx if not exclude[i]], dtype=int)
        if len(base_idx) == 0: continue
        rej['cand_days'] += 1; rej['cand'] += len(base_idx)
        if force:
            idx = base_idx; rej['buyable'] += len(idx)
        else:
            is_lu = luS[t, base_idx]; is_susp = ~traded[t, base_idx]
            is_notelig = ~elig[t, base_idx] & ~is_lu & ~is_susp
            rej['lu'] += int(is_lu.sum()); rej['susp'] += int(is_susp.sum()); rej['notelig'] += int(is_notelig.sum())
            idx = base_idx[traded[t, base_idx] & ~luS[t, base_idx] & elig[t, base_idx]]
            rej['buyable'] += len(idx)
        if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); curves = []; all_trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((e-a+1, 3)); trades = []
        for t in range(a, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (force or (traded[t, i] and not dnS[t, i]) or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-COSTS)
                    trades.append(dict(ent=ent[j], ex=t, i=int(i), r=float(r), sched=exd[j]))
                    hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [int(i) for i in cands[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq, 0)-1).min(0)
        curves.append(eq); all_trades.append(trades)
    return fin, mdd, np.array(curves), all_trades, rej

def panic_picks(t, exclude=None):
    U = main & valid[t] & ~ISST[t] & (Cf[t] >= 3) & np.isfinite(r20[t]) & np.isfinite(vr[t])
    if exclude is not None: U = U & ~exclude
    def qr(X):
        out = np.full(N, np.nan); idx = np.where(U & np.isfinite(X))[0]
        if len(idx): out[idx] = (np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
        return out
    score = np.where(U, qr(r20[t])+qr(vr[t]), np.inf)
    return [int(i) for i in np.argsort(score) if np.isfinite(score[i])]

def panic_run(a=S, e=E, exclude=None, force=False):
    """恐慌腿(冻结版/11 panic-only): nDN[t-1]>=50, t收盘买rank-sum最低, 3槽确定性, 持10日, 跌停/无价顺延. 单跑无seed.
    force=True(不可执行): 不剔入场日R>=9.5%/无价, exd日强行卖(Cf)."""
    K = 3; cap = np.full((K, 3), 1/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
    eq = np.zeros((e-a+1, 3)); trades = []
    rej = dict(panic_entry_days=0, attempted=0, rej_lu=0, rej_noprice=0, rej_held=0, filled=0, slots_offered=0)
    for t in range(a, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (force or (valid[t, i] and R[t, i] > -0.095) or t == e):
                r = Cf[t, i]/Cf[ent[j], i]-1; cap[j] *= (1+r-COSTS)
                trades.append(dict(ent=ent[j], ex=t, i=int(i), r=float(r), sched=exd[j])); hold[j] = -1
        if t < e and t-1 >= 0 and nDN[t-1] >= 50:
            rej['panic_entry_days'] += 1
            free = [j for j in range(K) if hold[j] < 0]; rej['slots_offered'] += len(free)
            if free:
                held = {h for h in hold if h >= 0}; filled = []
                for i in panic_picks(t-1, exclude):
                    if len(filled) >= len(free): break
                    rej['attempted'] += 1
                    if not force and i in held: rej['rej_held'] += 1; continue
                    if not force and not np.isfinite(C[t, i]): rej['rej_noprice'] += 1; continue
                    if not force and R[t, i] >= 0.095: rej['rej_lu'] += 1; continue
                    if i in held or i in filled: continue
                    filled.append(i)
                rej['filled'] += len(filled)
                for j, i in zip(free, filled): hold[j] = i; ent[j] = t; exd[j] = t+10
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Cf[t, hold[j]]/Cf[ent[j], hold[j]]
        eq[t-a] = v.sum(0)
    fin = eq[-1][None, :]; mdd = (eq/np.maximum.accumulate(eq, 0)-1).min(0)[None, :]
    return fin, mdd, eq[None, :, :], [trades], rej

def w4_signals(a=S, e=E, exclude=None):
    sig = {}; funnel = dict(base=0, rp50=0, band=0)
    for t in range(a+1, e):
        base_idx = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]))[0]
        if exclude is not None: base_idx = np.array([i for i in base_idx if not exclude[i]], dtype=int)
        funnel['base'] += len(base_idx)
        if len(base_idx) == 0: continue
        keep = base_idx[rp60[t-1, base_idx] <= 0.50]; funnel['rp50'] += len(keep)
        lst = []
        for i in keep:
            if not np.isfinite(O[t, i]) or O[t, i] <= 0: continue
            op = O[t, i]/Cf[t-1, i]
            if 0.96 <= op <= 0.97: lst.append(int(i))
        funnel['band'] += len(lst)
        if lst: sig[t] = lst
    return sig, funnel

def w4_exit(en, i, mode='normal'):
    if mode == 'same_day': return en
    x = en+1
    if mode == 'force_sell': return x
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def w4_run(a=S, e=E, nsim=30, exclude=None, mode='normal'):
    """W4(841引擎逐字占用逻辑): 首板次日开盘96-97%买, 次日收盘卖(跌停/停牌顺延至可卖日,可越窗末),
    单槽1万整手占比f, 30seeds. mode=force_sell(不可执行): en+1收盘强行卖; mode=same_day(不可执行,T+1作废): 入场日收盘卖."""
    sig, funnel = w4_signals(a, e, exclude)
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); curves = []; all_trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); tl = []; free = a
        for en in sorted(sig):
            if en < a or en >= e or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = w4_exit(en, i, mode)
            if x is None or (mode == 'normal' and x <= en): continue
            tl.append((en, x, i)); free = x+1
        trades = []; free2 = a
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en, i]; sh = int(10000//(bp*100))*100; f = sh*bp/10000 if sh > 0 else 0.0
            if f <= 0: continue
            trades.append(dict(ent=en, ex=x, i=int(i), r=float(Cf[x, i]/bp-1), f=float(f), sched=en+1))
            free2 = x+1
        cap = np.ones(3); eq = np.ones((e-a+1, 3)); ti = 0
        for t in range(a, e+1):
            while ti < len(trades) and trades[ti]['ex'] <= t:
                tr = trades[ti]; cap = cap*(1+tr['f']*(tr['r']-COSTS)); ti += 1
            eq[t-a] = cap
        # 窗末后才卖出的笔计入终值(841口径),曲线截到窗末
        while ti < len(trades):
            tr = trades[ti]; cap = cap*(1+tr['f']*(tr['r']-COSTS)); ti += 1
        fin[k] = cap; eq[-1] = cap
        mdd[k] = (eq/np.maximum.accumulate(eq, 0)-1).min(0)
        curves.append(eq); all_trades.append(trades)
    return fin, mdd, np.array(curves), all_trades, funnel

# ================= 856 T+1与涨跌停限制 =================
def defer_stats(name, trades_list):
    pooled = [tr for tl in trades_list for tr in tl]
    deferred = [tr for tr in pooled if tr['ex'] > tr['sched']]
    forced_end = [tr for tr in pooled if tr['ex'] == E and tr['sched'] > E]
    reasons = dict(dnS=0, susp_or_noprice=0, other=0)
    for tr in deferred:
        t, i = tr['sched'], tr['i']
        if t <= E and dnS[t, i]: reasons['dnS'] += 1
        elif t > E or not traded[t, i] or not valid[t, i]: reasons['susp_or_noprice'] += 1
        else: reasons['other'] += 1
    dd = [tr['ex']-tr['sched'] for tr in deferred]
    print(f'DEFER856 {name} pooled_trades={len(pooled)} sell_deferred={len(deferred)} '
          f'share={len(deferred)/max(len(pooled),1):.4%} defer_days_mean={np.mean(dd) if dd else 0:.2f} '
          f'max={max(dd) if dd else 0} first_sched_day_reason={reasons} forced_at_window_end={len(forced_end)}')

legs = {}
fin, mdd, cur, tr, rej = cold_run(); legs['COLD62'] = (fin, mdd, cur, tr)
print(f'ANCHOR856 COLD62 med={np.median(fin,0).round(4)} (62载0.5%中位2.5349)')
print(f'BUYREJ856 COLD62 gate_days={rej["gate_days"]} cand_stockdays={rej["cand"]} '
      f'rej_sealed_LU={rej["lu"]} ({rej["lu"]/max(rej["cand"],1):.4%}) rej_suspended={rej["susp"]} ({rej["susp"]/max(rej["cand"],1):.4%}) '
      f'rej_notelig_entryday={rej["notelig"]} ({rej["notelig"]/max(rej["cand"],1):.4%}) buyable={rej["buyable"]} ({rej["buyable"]/max(rej["cand"],1):.4%})')
fin, mdd, cur, tr, fun = w4_run(); legs['W4'] = (fin, mdd, cur, tr)
print(f'ANCHOR856 W4 med={np.median(fin,0).round(4)} (841中心0.5%中位3.7996)')
print(f'BUYREJ856 W4 base_cand={fun["base"]} rp50={fun["rp50"]} band96-97_signals={fun["band"]} '
      f'band_fill_share_of_rp50={fun["band"]/max(fun["rp50"],1):.4%} sealed_LU_buy_reject=0 (开盘96-97%带内不可能封涨停,定义上为0)')
fin, mdd, cur, tr, rejp = panic_run(); legs['PANIC'] = (fin, mdd, cur, tr)
print(f'ANCHOR856 PANIC term={fin[0].round(4)} (P1冻结载0.5%2.0441,窗或异)')
print(f'BUYREJ856 PANIC panic_entry_days={rejp["panic_entry_days"]} slots_offered={rejp["slots_offered"]} '
      f'attempted_ranked_picks={rejp["attempted"]} rej_Rge9.5={rejp["rej_lu"]} rej_noprice={rejp["rej_noprice"]} '
      f'rej_held={rejp["rej_held"]} filled={rejp["filled"]} '
      f'reject_share_of_attempted={(rejp["rej_lu"]+rejp["rej_noprice"])/max(rejp["attempted"],1):.4%}')

for name, (fin, mdd, cur, tr) in legs.items():
    s = summ(fin, mdd, cur, tr, S, E)
    print(f'BASE856 {name} {json.dumps(s, ensure_ascii=False)}')
    defer_stats(name, tr)

print('T1_856 COLD62/PANIC hold=10日,T+1从不绑定(入场后第10日才卖),绑定笔数=0; W4 hold=1日为T+1下限,同日卖为不可执行对照见下')
# 不可执行强行成交对照
variants = [('COLD62_force_close', lambda: cold_run(force=True), 'COLD62'),
            ('PANIC_force_close', lambda: panic_run(force=True), 'PANIC'),
            ('W4_force_sell_en+1', lambda: w4_run(mode='force_sell'), 'W4'),
            ('W4_same_day_sell_T1_void', lambda: w4_run(mode='same_day'), 'W4')]
for vname, fn, base_name in variants:
    fin2, mdd2, cur2, tr2, _ = fn(); fin0 = legs[base_name][0]
    print(f'FORCE856 {vname} UNEXECUTABLE med={np.median(fin2,0).round(4)} base_med={np.median(fin0,0).round(4)} '
          f'diff_med={np.round(np.median(fin2,0)-np.median(fin0,0),4)} '
          f'ratio_med={np.round(np.median(fin2,0)/np.median(fin0,0),4)} ntr_med={np.median([len(t) for t in tr2]):.0f} '
          f'(base_ntr_med={np.median([len(t) for t in legs[base_name][3]]):.0f})')
for name, fn in [('COLD62', lambda a, e: cold_run(a, e)), ('W4', lambda a, e: w4_run(a, e)),
                 ('PANIC', lambda a, e: panic_run(a, e))]:
    f1 = fn(S, didx['2023-12-29'])[0]; f2 = fn(didx['2024-01-02'], E)[0]
    print(f'SEG856 {name} 2021-23_med05={np.median(f1[:,1]):.4f} 2024-26_med05={np.median(f2[:,1]):.4f}')
print(f'EW856 mainboard_eqw_term_win={lvl[E]/lvl[S-1]:.4f}')
print('TRIALS856 零新参零参数搜索;强行成交/T+1作废均为不可执行口径,只量限制的终值影响')
print('NOTE856 paper only; 封板判定用日线近似(luS/dnS/R>=9.5%),盘中排队成交未核实')
print('DONE856')
