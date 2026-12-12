#!/usr/bin/env python3
"""859 策略间相关性矩阵与组合:W4+冷门62版+R2公告窄口等权组合终值/回撤(纸面,不下单).

腿定义(全部继承,本项零参数搜索):
- COLD62: 57项引擎原样(62定稿D+门lag1:信号t-1收盘候选pct(r20)>0.6&pct(off60)<=0.2&
  pct(amt20)<=0.2,门=主板等权lvl>MA20在入场日t判定,t收盘锚入场,8槽持10日收盘卖,
  封涨停剔除/跌停停牌顺延,30 seeds).基线须复现57:0.25/0.5/1%中位3.1188/2.5349/1.6756.
  注:510项冷门为497干净口径(门用t-1,终值1.9264),与62版不同,本项按题用62版并披露门时点.
- W4: 841中心格/57引擎(前日涨停R>=9.5%、t-2无涨停、rp60<=0.50、价>=3、PIT非ST,
  次日开盘比[0.960,0.970]开盘买,次日收盘卖跌停顺延,单票1万整手f,30 seeds rng.choice).
  基线须复现841/57:5.3617/3.7996/1.9034,信号247.
- R2: 103合并两格(控股权变更ctrl_change+业绩预增标题明示earn_up,全时段公告后首个可买
  开盘买:一字涨停/停牌顺延<=10日,非一字涨停开/跌停开计可买,入场PIT非ST前收>=3,
  持5日收盘卖跌停顺延),单票顺序篮子30 seeds rng.integers,f=1(103/510腿口径).
  基线须复现103/510:事件5227,终值中位约0.0185/0.0103/0.0032.
组合:袖级等权1/3,主口径月调仓(57口径:每月首交易日调回1/3,月内漂移,调仓成本未扣);
敏感性周再平衡(510口径:周收益=各腿周简单收益均值连乘).另报W4+COLD62两袖月调仓
(隔离R2拖累)与随机权重对照(Dirichlet(1,1,1)30抽月调仓,57同法).
相关:日收益/周收益Pearson,30种子同号配对中位;下跌周(主板等权周收益<0)周相关.
对照:主板等权毛(lvl,含首日口径同57).57项62+W4+41等权4.1775为引用对比,不重跑41.
面板 cache_full5_v2+bs_aligned_v2;公告 classified 分片(第4项).路径可用环境变量覆盖.
等权组合为事后构造,与单票决策互斥,仅研究.
"""
import os, glob, hashlib, datetime as dt, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats

W = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
ANN = os.environ.get('ANN_DIR', os.path.expanduser(
    '~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'))
for f in (f'{W}/data/cache_full5_v2.npz', f'{W}/bs_aligned_v2.npz'):
    print(f'MANIFEST859 {f} sha256={hashlib.sha256(open(f,"rb").read()).hexdigest()} bytes={os.path.getsize(f)}', flush=True)
d = np.load(f'{W}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; cidx = {s[-6:]: i for i, s in enumerate(syms)}
bs = np.load(f'{W}/bs_aligned_v2.npz'); ISST = bs['isST'].astype(bool)
assert list(bs['days']) == days and list(bs['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f'PANEL859 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}')
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = pd.DataFrame(Hf).rolling(60).max().values; off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t] & np.isfinite(x[t]))[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
S = di['2021-01-04']; E = di['2026-11-30']; ND = E-S+1
print(f'WINDOW859 {days[S]}..{days[E]} ndays={ND} cand_cold_cells={int(mask[S:E+1].sum())} gate_above_days_in_win={int(above[S:E].sum())}')
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ['0.25%', '0.5%', '1%']; NSEED = 30

# ---------- COLD62 (57 engine verbatim) ----------
def cold_run():
    K, Hd, lag = 8, 10, 1; cands = [None]*T
    for t in range(S, E):
        if not above[t]: continue
        idx = np.where(mask[t-lag] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    curves = np.zeros((NSEED, ND, 3)); ntr = np.zeros(NSEED); active = np.zeros((NSEED, ND))
    for k in range(NSEED):
        rng = np.random.default_rng(k); cap = np.full((K, 3), 1.0/K)
        hold = [-1]*K; ent = [0]*K; exd = [0]*K; eq = np.zeros((ND, 3)); tl = 0
        for t in range(S, E+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    cap[j] *= (1 + P[t, i]/P[ent[j], i]-1 - COSTS); tl += 1; hold[j] = -1
            if t < E and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(P[t, hold[j]]/P[ent[j], hold[j]])
            eq[t-S] = v.sum(0); active[k, t-S] = sum(h >= 0 for h in hold)
        curves[k] = eq; ntr[k] = tl
    return curves, ntr, active

# ---------- baskets (57/510 verbatim) ----------
def basket_curves(cands, choice=False):
    by_day = {}
    for c in cands: by_day.setdefault(c['en'], []).append(c)
    curves = np.ones((NSEED, ND, 3)); ntr = np.zeros(NSEED); active = np.zeros((NSEED, ND))
    for sd in range(NSEED):
        rng = np.random.default_rng(sd); free = -1; taken = []
        for en in sorted(by_day):
            if en <= free or en > E: continue
            lst = by_day[en]
            c = lst[int(rng.choice(len(lst))) if choice else int(rng.integers(len(lst)))]
            taken.append(c); free = c['ex']
        ntr[sd] = len(taken); cap = np.ones(3); cur = None; ti = 0
        for t in range(S, E+1):
            while ti < len(taken) and taken[ti]['en'] <= t and cur is None:
                cur = taken[ti]; ti += 1
            if cur is not None and t >= cur['en']:
                active[sd, t-S] = 1
                if t >= cur['ex']:
                    cap = cap*(1+cur['f']*(cur['ret']-COSTS)); curves[sd, t-S] = cap; cur = None
                else:
                    fac = (1+cur['ret'])*Cf[t, cur['i']]/Cf[cur['ex'], cur['i']]
                    curves[sd, t-S] = cap*(1+cur['f']*(fac-1))
            else:
                curves[sd, t-S] = cap
    return curves, ntr, active

# W4 events (841 centre / 57)
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60, 1e-12)
evw4 = []
for en in range(S, E):
    cand = np.where(LU[en-1] & ~LU[en-2] & main & valid[en-1] & ~ISST[en-1]
                    & (Cf[en-1] >= 3) & np.isfinite(rp60[en-1]) & (rp60[en-1] <= 0.5))[0]
    for i in cand:
        op = O[en, i]/Cf[en-1, i] if np.isfinite(O[en, i]) else np.nan
        if not (0.96 <= op <= 0.97): continue
        x = en+1
        while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
        if x >= T or not np.isfinite(C[x, i]): continue
        p = O[en, i]; sh = int(10000//(p*100))*100; f = sh*p/10000 if sh > 0 else 0.0
        evw4.append(dict(en=en, ex=x, ret=float(C[x, i]/p-1), f=float(f), i=int(i)))

# R2 events (103 build_103, hold5 only)
def exit_idx(en, i, h=5):
    ex = en+h
    for _ in range(60):
        if ex >= T: return None
        if np.isfinite(C[ex, i]) and R[ex, i] > -0.095: return ex
        ex += 1
    return None
ann_files = sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.csv'))
print(f'ANN859 files={len(ann_files)} dir={ANN} (年度CSV,与103所用parquet同表,本机无parquet引擎)')
cl = pd.concat([pd.read_csv(f, dtype={'code': str}) for f in ann_files], ignore_index=True)
print(f'ANN859 rows={len(cl)} categories={cl.category.value_counts().to_dict()}')
evr2 = []; funnel = {}
for cat in ('ctrl_change', 'earn_up'):
    e = cl[cl.category == cat].copy(); e['code6'] = e.code.astype(str).str.zfill(6)
    e = e.sort_values('disclose_ts').drop_duplicates(['code6', 'signal_date'], keep='first')
    rows = []
    for r in e.itertuples():
        sd_ = str(r.signal_date)[:10]
        if sd_ not in di or r.code6 not in cidx: continue
        t0, i = di[sd_], cidx[r.code6]; entry = None
        for k in range(11):
            t = t0+k
            if t >= T: break
            prev, o = Cf[t-1, i], O[t, i]
            if not np.isfinite(o) or o <= 0: continue
            if not np.isfinite(prev) or prev < 3: entry = 'drop'; break
            if ISST[t, i]: entry = 'drop'; break
            gap = o/prev-1
            one_word = bool(np.isfinite(H[t, i]) and H[t, i] == L[t, i])
            if gap >= 0.095 and one_word: continue
            entry = (t, o); break
        if entry is None or entry == 'drop': continue
        t, o = entry; ex = exit_idx(t, i, 5)
        if ex is None: continue
        rows.append(dict(en=t, ex=ex, ret=float(C[ex, i]/o-1), f=1.0, i=int(i),
                         code=r.code6, entry_date=days[t], cat=cat))
    # 103: dedup same code+entry_date within category (sort signal/disclose approximated by en order kept)
    seen = set(); ded = []
    for r_ in rows:
        key = (r_['code'], r_['entry_date'])
        if key in seen: continue
        seen.add(key); ded.append(r_)
    funnel[cat] = (len(rows), len(ded)); evr2 += ded
print(f'FUNNEL859 events W4={len(evw4)} R2={len(evr2)} R2_by_cat_rows_dedup={funnel} (103载合并5227)')

cold_cur, cold_ntr, cold_act = cold_run()
w4_cur, w4_ntr, w4_act = basket_curves(evw4, choice=True)
r2_cur, r2_ntr, r2_act = basket_curves(evr2, choice=False)
LEGS = {'COLD62': cold_cur, 'W4': w4_cur, 'R2': r2_cur}
NTR = {'COLD62': cold_ntr, 'W4': w4_ntr, 'R2': r2_ntr}
ACT = {'COLD62': (cold_act > 0).mean(), 'W4': w4_act.mean(), 'R2': r2_act.mean()}
for nm in LEGS:
    print(f'LEG859 {nm} ntr_med={int(np.median(NTR[nm]))} ntr_range={int(min(NTR[nm]))}-{int(max(NTR[nm]))} active_share={ACT[nm]:.4f}')
for nm, exp in (('COLD62', [3.1188, 2.5349, 1.6756]), ('W4', [5.3617, 3.7996, 1.9034]),
                ('R2', [0.0185, 0.0103, 0.0032])):
    got = [float(np.median(LEGS[nm][:, -1, ci])) for ci in range(3)]
    print(f'BASELINE859 {nm} daily_term_med=' + '/'.join(f'{g:.4f}' for g in got)
          + ' expected=' + '/'.join(f'{e:.4f}' for e in exp))

# ---------- weekly / stats ----------
wk_key = [dt.date.fromisoformat(x).isocalendar()[:2] for x in days[S:E+1]]
last_idx = {}
for i, k in enumerate(wk_key): last_idx[k] = i
wkeys = sorted(last_idx); wpos = np.array([last_idx[k] for k in wkeys])
def weekly_ret(curve1d):
    lv = curve1d[wpos]; prev = np.concatenate([[1.0], lv[:-1]])
    return lv/prev-1
ew_curve = lvl[S:E+1]/lvl[S-1] if S > 0 else lvl[S:E+1]
# 57口径:主板等权毛终值含首日;此处曲线锚S-1,终值=lvl[E]/lvl[S-1]
print(f'EW859 mainboard_eqw_gross term={ew_curve[-1]:.4f} weeks={len(wkeys)} (57载毛1.3631)')
wk_ew = weekly_ret(ew_curve)
def mdd(eq): return float((eq/np.maximum.accumulate(eq)-1).min())
def seg_year(eq):
    """eq: 日曲线(锚S-1=1需外部prepend时处理);此处eq[0]为S日值,起点因子用1.0锚于S-1."""
    yrs = np.array([int(x[:4]) for x in days[S:E+1]])
    def fac(sel, first_anchor=False):
        idx = np.where(sel)[0]
        if len(idx) == 0: return np.nan
        a = 1.0 if first_anchor else eq[idx[0]-1]
        return eq[idx[-1]]/a
    return (fac(yrs <= 2023, True), fac(yrs >= 2024),
            [fac(yrs == y, y == 2021) for y in range(2021, 2027)])
def stats_line(name, curves):  # curves seed,day,cost
    for ci in range(3):
        eqs = curves[:, :, ci]; term = eqs[:, -1]
        mdds = np.array([mdd(np.concatenate([[1.0], eqs[i]])) for i in range(len(eqs))])
        s1 = np.array([seg_year(eqs[i])[0] for i in range(len(eqs))])
        s2 = np.array([seg_year(eqs[i])[1] for i in range(len(eqs))])
        yr = np.array([seg_year(eqs[i])[2] for i in range(len(eqs))])
        wk = np.array([weekly_ret(eqs[i]) for i in range(len(eqs))])
        wk_t = np.array([stats.ttest_1samp(wk[i], 0).statistic for i in range(len(wk))])
        ex_t = np.array([stats.ttest_1samp(wk[i]-wk_ew, 0).statistic for i in range(len(wk))])
        print(f'STAT859 {name}@{CLAB[ci]} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} '
              f'p90={np.percentile(term,90):.4f} mdd_daily_med={np.median(mdds):.4f} '
              f'seg21-23_med={np.median(s1):.4f} seg24-26_med={np.median(s2):.4f} '
              f'years_med=' + '/'.join(f'{np.median(yr[:, j]):.4f}' for j in range(6)) +
              f' wk_t_med={np.median(wk_t):.2f} vsEW_wk_t_med={np.median(ex_t):.2f} '
              f'wk_mean_med={np.median(wk.mean(1))*100:.4f}% wk_std_med={np.median(wk.std(1, ddof=1))*100:.4f}%')
for nm in LEGS: stats_line(f'LEG_{nm}', LEGS[nm])

# ---------- correlations ----------
names = list(LEGS)
def daily_ret(curve1d):
    prev = np.concatenate([[1.0], curve1d[:-1]]); return curve1d/prev-1
for ci in range(3):
    for a in range(3):
        for b in range(a+1, 3):
            cd = [np.corrcoef(daily_ret(LEGS[names[a]][sd, :, ci]),
                              daily_ret(LEGS[names[b]][sd, :, ci]))[0, 1] for sd in range(NSEED)]
            cw = [np.corrcoef(weekly_ret(LEGS[names[a]][sd, :, ci]),
                              weekly_ret(LEGS[names[b]][sd, :, ci]))[0, 1] for sd in range(NSEED)]
            print(f'CORR859@{CLAB[ci]} {names[a]}~{names[b]} daily_med={np.median(cd):.4f} '
                  f'daily_p10={np.percentile(cd,10):.4f} daily_p90={np.percentile(cd,90):.4f} '
                  f'weekly_med={np.median(cw):.4f} weekly_p10={np.percentile(cw,10):.4f} weekly_p90={np.percentile(cw,90):.4f}')
down = wk_ew < 0
print(f'DOWNWEEKS859 n={int(down.sum())}/{len(wkeys)}')
for a in range(3):
    for b in range(a+1, 3):
        cw = [np.corrcoef(weekly_ret(LEGS[names[a]][sd, :, 1])[down],
                          weekly_ret(LEGS[names[b]][sd, :, 1])[down])[0, 1] for sd in range(NSEED)]
        print(f'CORR_DOWN859@0.5% {names[a]}~{names[b]} weekly_med={np.median(cw):.4f}')

# ---------- combos: monthly rebalance (57) ----------
month_first = np.zeros(ND, bool); seen_m = set()
for i, x in enumerate(days[S:E+1]):
    if x[:7] not in seen_m: month_first[i] = True; seen_m.add(x[:7])
def combo_monthly(members, weights=None):
    """weights: None=等权;或 (nseed, nmem) 固定目标权重(随机权重对照).返回 seed,day,cost."""
    out = np.zeros((NSEED, ND, 3)); turn = np.zeros(NSEED)
    for sd in range(NSEED):
        w0 = np.array(weights[sd], float) if weights is not None else np.ones(len(members))/len(members)
        for ci in range(3):
            rets = np.array([daily_ret(LEGS[m][sd, :, ci]) for m in members])  # mem,day
            val = w0.copy(); eq = np.zeros(ND)
            for t in range(ND):
                if month_first[t] and t > 0:
                    tot = val.sum(); turn[sd] += 0.5*np.abs(val/tot-w0).sum() if ci == 1 else 0
                    val = w0*tot
                val = val*(1+rets[:, t]); eq[t] = val.sum()
            out[sd, :, ci] = eq
    return out, turn
combo3, turn3 = combo_monthly(['COLD62', 'W4', 'R2'])
print(f'TURN859 combo3_monthly mean_month_turnover={turn3.mean()/max(len(seen_m)-1,1):.4f} months={len(seen_m)} (调仓成本未扣)')
stats_line('COMBO_COLD62+W4+R2_monthlyEW', combo3)
combo2, turn2 = combo_monthly(['COLD62', 'W4'])
print(f'TURN859 combo2_monthly mean_month_turnover={turn2.mean()/max(len(seen_m)-1,1):.4f}')
stats_line('COMBO_COLD62+W4_monthlyEW', combo2)
# weekly-rebalance sensitivity (510): weekly ret mean -> rebuild pseudo daily curve at week ends, forward-fill
def combo_weekly(members):
    out = np.ones((NSEED, ND, 3))
    for ci in range(3):
        wk = np.mean([np.array([weekly_ret(LEGS[m][sd, :, ci]) for sd in range(NSEED)]) for m in members], axis=0)
        eqw = np.cumprod(1+wk, axis=1)
        for sd in range(NSEED):
            curve = np.ones(ND); curve[wpos] = eqw[sd]
            # forward fill between week ends (mdd/seg approx, disclosed)
            last = 1.0
            for t in range(ND):
                if t in set(wpos.tolist()): last = curve[t]
                curve[t] = last
            out[sd, :, ci] = curve
    return out
stats_line('COMBO_COLD62+W4+R2_weeklyEW_sens', combo_weekly(['COLD62', 'W4', 'R2']))
# random weights control (57同法,0.5%主报三档同批)
rng = np.random.default_rng(57); rw = rng.dirichlet([1, 1, 1], size=NSEED)
combo_rw, _ = combo_monthly(['COLD62', 'W4', 'R2'], weights=rw)
stats_line('COMBO_randomW_monthly_ctrl', combo_rw)
print('REF859 57项62+W4+41等权月调仓终值中位0.25/0.5/1%=5.3097/4.1775/2.5862 回撤-0.1899 (引用TODO第57项,本项换R2腿不重跑41)')
print('REF859 510项497冷门+W4周再平衡终值2.8957回撤-0.1891,冷门+R2终值0.1886 (引用TODO第510项,冷门口径不同)')
print('TRIALS859 combos=3腿等权月调仓+周再平衡敏感性+2袖对照+随机权重30抽对照,各x3成本;相关3对x3成本x日/周+下跌周;腿参数全继承62/841中心/103,本项零搜索零选优;历史累计约15000组参数选择偏差不消除')
print('NOTE859 袖级等权事后构造:冷门8槽+W4单票+R2单票三袖同时运转,与单票决策互斥仅研究;调仓成本未扣(换手见TURN859);R2预增标题明示子集真实全集未核实,非一字涨停开/跌停开成交假设未核实;62门在入场日t以当日等权lvl判定(57原口径,497干净版门用t-1终值1.9264见510);Cf拆股调整分红未核实;滑点超出成本未核实;退市最后崩跌段完整性未核实.纸面不下单.')
print('DONE859')
