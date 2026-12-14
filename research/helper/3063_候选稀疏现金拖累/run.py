#!/usr/bin/env python3
"""3063 冷门候选稀疏与现金拖累: 只归因, 不调参/不改槽数规则. paper only.
冷门引擎逐字复用3056/3037 (D lag1, 8槽, 持10日, T+1收盘买, |R|>25%计0, 30种子);
仅在run()内加占用/现金记账 (不耗rng, 选股不变), 以全期中位2.3811与
零候选203/1430日复刻为校验. 精确复权等权锚逐字复用3056/3054 (周t/对照/现金停泊诊断).
口径:
- 信号候选/日 = mask[t]计数, t in [s,e) 共1430日 (3056 FUNNEL口径);
  可买候选/日 = cand_lists在t日的名单长 (mask[t-1]&有成交&合格&非封涨停), 无名单计0.
- 槽占用率 = 当日收盘卖/买之后持仓槽数/8; 现金占比(市值) = 空槽cap之和/当日净值.
  占用统计取t in [s,e) (末日强制清仓不计). 逐年月占用为全期连续运行按日历切片
  (不重置, 无段首空仓伪影); 逐年终值另报3056口径独立重跑中位.
- 满仓反事实(诊断, 不可执行/未核实, 非新规则): 每日反事实收益 =
  当日净值变化/前日收盘已投资市值 (空槽现金假设赚与已投资部分相同%收益,
  含把离场成本同比例放大); 无候选日根本无票可买、重复持仓/容量均未核实.
- 现金停泊反事实(诊断): 实际日收益 + 前日现金权重*当日精确复权等权日收益 (无成本毛复权).
formal_pass=0 (奇半<2/周t不显著, 同3056)."""
import sys, os, math, datetime
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎 (3056/3037 verbatim + 占用记账) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P[t, ii] = (o+0.5)/len(ii)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
lastdigit = np.array([int(s[-1]) for s in syms])

def cand_lists(s, e, univ=None, random=False):
    out = {}
    for t in range(s, e):
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s, e, cands):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    occ = np.zeros(e-s+1); cashval = np.zeros(e-s+1); nbuy = np.zeros(e-s+1, int)
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, True))
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                nbuy[t-s] = len(pick)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum(); occ[t-s] = float((hold >= 0).sum())/K
        cashval[t-s] = float(cap[hold < 0].sum())
    return eq, trades, occ, cashval, nbuy

def stats(seeds, cost, s, e, cands):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, *_ = run(sd, cost, s, e, cands); terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms)

def bootstrap_p10(trades, cost, nb=500):
    f = np.array([1+t[3]-cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); out = []; per = n//8
    for _ in range(nb):
        samp = rng.choice(f, size=per*8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
cand = cand_lists(s, e); cand_r = cand_lists(s, e, random=True)
cn = np.array([int(mask[t].sum()) for t in range(s, e)])          # 信号候选
bn = np.array([len(cand.get(t, [])) for t in range(s, e)])       # 可买候选
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")
print(f"BUYABLE cand/day median={np.median(bn):.1f} mean={np.mean(bn):.2f} zero_days={int((bn==0).sum())}/{len(bn)} p10={np.percentile(bn,10):.1f} p90={np.percentile(bn,90):.1f} max={bn.max()}")
def maxstreak(a):
    best = cur = 0
    for x in a: cur = cur+1 if x else 0; best = max(best, cur)
    return best
print(f"ZERO_STREAK signal_max_consec={maxstreak(cn==0)} buyable_max_consec={maxstreak(bn==0)}")
seeds = list(range(30)); res = {}
for cost in (0.0025, 0.005, 0.01):
    res[cost] = stats(seeds, cost, s, e, cand); r = res[cost]
    print(f"COST {cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")
print("REPLICA3056 full med should=2.3811 zero=203/1430")

# ---------- 全期连续运行: 占用/现金逐种子 ----------
EQ, OCC, CASHW, NBUY = [], [], [], []
for sd in seeds:
    eq, tr, occ, cashval, nbuy = run(sd, 0.005, s, e, cand)
    EQ.append(eq); OCC.append(occ); CASHW.append(cashval/eq); NBUY.append(nbuy)
EQ = np.array(EQ); OCC = np.array(OCC); CASHW = np.array(CASHW); NBUY = np.array(NBUY)
occ_days = OCC[:, :-1]; cash_days = CASHW[:, :-1]   # t in [s,e)
print(f"OCC full mean={occ_days.mean():.4f} median_day_seedmed={np.median(np.median(occ_days,axis=0)):.4f} "
      f"cashw_mean={cash_days.mean():.4f} cash_slot_mean={1-occ_days.mean():.4f}")
for lab, cond in [('occ=0', occ_days == 0), ('occ<=0.5', occ_days <= 0.5),
                  ('occ<1', occ_days < 1), ('occ=1', occ_days == 1)]:
    print(f"OCCDIST {lab} share={cond.mean():.4f}")
per_seed_occ = occ_days.mean(axis=1); per_seed_cash = cash_days.mean(axis=1)
print(f"OCC per_seed_mean min={per_seed_occ.min():.4f} max={per_seed_occ.max():.4f} "
      f"corr_occ_terminal={np.corrcoef(per_seed_occ, EQ[:,-1])[0,1]:.4f} n=30")
print(f"BUYFILL buys/day_seedmean={NBUY[:,:-1].mean():.4f} days_with_buy_share={(NBUY[:,:-1]>0).mean():.4f} "
      f"free_slot_unfilled_note=buyable_zero_share={float((bn==0).mean()):.4f}")

# ---------- 精确复权等权锚 (3056 verbatim condensed) ----------
ret_raw = np.full_like(C, np.nan); ret_raw[1:] = C[1:]/C[:-1]-1
idx = [i for i, x in enumerate(days) if "2021-01-04" <= x <= "2026-11-30"]
mask3039 = np.zeros_like(C, bool)
for i in idx: mask3039[i] = (~isST[i-1]) & (C[i-1] >= 3) & np.isfinite(ret_raw[i])
import pandas as pd
df = pd.read_parquet(W/"18w-work/data/daily_bs.parquet",
                     columns=['date', 'code', 'close', 'preclose', 'tradestatus', 'pctChg'])
df['date'] = df['date'].astype(str).str[:10]
df['code'] = df['code'].str.replace('.', '', regex=False)
df = df[df['date'].isin(set(days)) & df['code'].isin(set(syms)) & (df.tradestatus == 1)]
didx = {x: i for i, x in enumerate(days)}; sidx = {x: i for i, x in enumerate(syms)}
ti = df['date'].map(didx).to_numpy(); si = df['code'].map(sidx).to_numpy()
def scatter(vals):
    M = np.full(C.shape, np.nan); M[ti, si] = vals; return M
Rr = scatter(df['close'].to_numpy(float)); Pp = scatter(df['preclose'].to_numpy(float))
r_true = Rr/Pp - 1
r_unadj = np.full_like(C, np.nan); r_unadj[1:] = Rr[1:]/Rr[:-1]-1
f = np.full_like(C, np.nan); f[1:] = Pp[1:]/Rr[:-1]
common = mask3039 & np.isfinite(r_true) & np.isfinite(r_unadj) & np.isfinite(f) & (Pp > 0)
ew_new = np.zeros(T); ew_new_n = np.zeros(T, int)
for i in idx:
    ew_new_n[i] = int(common[i].sum())
    ew_new[i] = np.nanmean(r_true[i, common[i]]) if ew_new_n[i] > 50 else 0.0
nav_new = np.cumprod(1+ew_new[idx]); mdd_new = (nav_new/np.maximum.accumulate(nav_new)-1).min()
print(f"BENCH_NEW precise-adj terminal={nav_new[-1]:.4f} mdd={mdd_new:.4f} mean_daily%={ew_new[idx].mean()*100:.4f} n_med={int(np.median(ew_new_n[idx]))}")

# ---------- 现金拖累反事实 (诊断, 不可执行) ----------
cf_full, cf_park = [], []
for k in range(30):
    eq = EQ[k]; cashval = CASHW[k]*eq; inv = eq - cashval
    deq = np.diff(eq); inv_prev = inv[:-1]
    cf_ret = np.where(inv_prev > 1e-12, deq/np.maximum(inv_prev, 1e-12), 0.0)
    cf_full.append(np.concatenate([[1.0], np.cumprod(1+cf_ret)]))
    act_ret = deq/eq[:-1]; w_cash_prev = cashval[:-1]/eq[:-1]
    park_ret = act_ret + w_cash_prev*ew_new[s+1:e+1]
    cf_park.append(np.concatenate([[1.0], np.cumprod(1+park_ret)]))
cf_full = np.array(cf_full); cf_park = np.array(cf_park)
for lab, arr in [('ACTUAL', EQ), ('CF_FULLINVEST_diag', cf_full), ('CF_CASHPARK_EW_diag', cf_park)]:
    term = arr[:, -1]
    print(f"DRAG {lab} terminal_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} p90={np.percentile(term,90):.4f}")
print(f"DRAG ratio full/actual_med={np.median(cf_full[:,-1])/np.median(EQ[:,-1]):.4f} "
      f"park/actual_med={np.median(cf_park[:,-1])/np.median(EQ[:,-1]):.4f} "
      f"implied_drag_full={1-np.median(EQ[:,-1])/np.median(cf_full[:,-1]):.4f}")
# 槽数缩放假想(诊断): 同等每槽边际、占用率假想100% -> exp(ln(终值)/平均占用), 需不存在的候选, 不可执行
slotscale = np.exp(np.log(EQ[:, -1])/per_seed_occ)
print(f"DRAG CF_SLOTSCALE_diag terminal_med={np.median(slotscale):.4f} ratio_vs_actual={np.median(slotscale)/np.median(EQ[:,-1]):.4f}")
act_std, cf_std, w_ew_sum = [], [], []
for k in range(30):
    eq = EQ[k]; cashval = CASHW[k]*eq; inv = eq-cashval
    act_std.append(np.std(np.diff(eq)/eq[:-1]))
    cf_std.append(np.std(np.where(inv[:-1] > 1e-12, np.diff(eq)/np.maximum(inv[:-1], 1e-12), 0.0)))
    w_ew_sum.append(np.sum((cashval[:-1]/eq[:-1])*ew_new[s+1:e+1]))
print(f"DRAG daily_std_med actual={np.median(act_std):.4f} cf_fullinvest={np.median(cf_std):.4f} "
      f"cash_timing_sum_w_ew_med={np.median(w_ew_sum):.4f}")

# ---------- 逐年: 候选/零占比/占用/现金 (全期切片) + 独立重跑终值 ----------
def seg(a, b):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee)), ss, ee
seg1, _, _ = seg('2021-01-04', '2023-12-31'); seg2, _, _ = seg('2024-01-01', '2026-11-30')
print(f"SEG 2021-23 med={seg1['med']:.4f} p10={seg1['p10']:.4f} | 2024-26 med={seg2['med']:.4f} p10={seg2['p10']:.4f}")
year_rows = []
for y in range(2021, 2027):
    r, ss, ee = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
    lo, hi = max(ss, s), min(ee, e)              # 全期切片日历界
    a, b = lo-s, hi-s                            # EQ列: [a,b]含; 占用日[a,b)
    cn_y = cn[a:b]; bn_y = bn[a:b]
    occ_y = OCC[:, a:b]; cash_y = CASHW[:, a:b]
    prev = EQ[:, a-1] if a > 0 else np.ones(30)
    slice_ret = EQ[:, b]/prev
    cf_y = cf_full[:, b]/(cf_full[:, a-1] if a > 0 else 1.0)
    park_y = cf_park[:, b]/(cf_park[:, a-1] if a > 0 else 1.0)
    ew_y = float(np.prod(1+ew_new[lo:hi+1]))
    row = dict(y=y, nd=b-a, cn_mean=cn_y.mean(), cn_med=np.median(cn_y),
               cn_zero=(cn_y == 0).mean(), bn_mean=bn_y.mean(), bn_med=np.median(bn_y),
               bn_zero=(bn_y == 0).mean(), occ=occ_y.mean(), cash=cash_y.mean(),
               occ_full_share=(occ_y == 1).mean(), occ_half_share=(occ_y <= 0.5).mean(),
               term=r['med'], p10=r['p10'], dd=r['dd'], slice_med=np.median(slice_ret),
               cf_med=np.median(cf_y), park_med=np.median(park_y), ew=ew_y)
    year_rows.append(row)
    print(f"YEAR {y} ndays_occ={row['nd']} cand_mean={row['cn_mean']:.2f} cand_med={row['cn_med']:.1f} cand_zero={row['cn_zero']:.4f} "
          f"buyable_mean={row['bn_mean']:.2f} buyable_med={row['bn_med']:.1f} buyable_zero={row['bn_zero']:.4f} "
          f"occ_mean={row['occ']:.4f} cashw_mean={row['cash']:.4f} occ_full_share={row['occ_full_share']:.4f} occ_le_half_share={row['occ_half_share']:.4f} "
          f"term_indep_med={row['term']:.4f} p10={row['p10']:.4f} dd={row['dd']:.4f} slice_med={row['slice_med']:.4f} "
          f"cf_full_slice_med={row['cf_med']:.4f} cf_park_slice_med={row['park_med']:.4f} ew_new={row['ew']:.4f}")

# ---------- 相关: 逐年(n=6小样本) 与 逐月 ----------
def spearman(x, y):
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y))
    return float(np.corrcoef(rx, ry)[0, 1])
yo = np.array([r['occ'] for r in year_rows]); yz = np.array([r['cn_zero'] for r in year_rows])
yc = np.array([r['cn_mean'] for r in year_rows]); yr = np.array([r['slice_med'] for r in year_rows])
yt = np.array([r['term'] for r in year_rows])
for lab, x, yv in [('occ_vs_slice', yo, yr), ('zero_vs_slice', yz, yr),
                   ('candmean_vs_slice', yc, yr), ('occ_vs_indepterm', yo, yt)]:
    print(f"CORR_YEAR n=6 {lab} pearson={np.corrcoef(x,yv)[0,1]:.4f} spearman={spearman(x,yv):.4f}")
months = []
for t in range(s, e+1):
    key = days[t][:7]
    if not months or months[-1][0] != key: months.append([key, t, t])
    else: months[-1][2] = t
mo_occ, mo_cash, mo_ret, mo_zero, mo_cand = [], [], [], [], []
for key, lo, hi in months:
    a, b = lo-s, hi-s
    mo_occ.append(OCC[:, a:b].mean() if b > a else OCC[:, a].mean())
    mo_cash.append(CASHW[:, a:b].mean() if b > a else CASHW[:, a].mean())
    prev = EQ[:, a-1] if a > 0 else np.ones(30)
    mo_ret.append(np.median(EQ[:, b]/prev-1))
    mo_zero.append((cn[a:b] == 0).mean() if b > a else float(cn[a] == 0))
    mo_cand.append(cn[a:b].mean() if b > a else cn[a])
mo_occ, mo_cash, mo_ret = map(np.array, (mo_occ, mo_cash, mo_ret))
mo_zero, mo_cand = np.array(mo_zero), np.array(mo_cand)
print(f"MONTHS n={len(months)} {months[0][0]}..{months[-1][0]} occ_mean={mo_occ.mean():.4f} ret_med_month={np.median(mo_ret):.4f}")
for lab, x, yv in [('occ_vs_same_ret', mo_occ, mo_ret), ('occ_vs_next_ret', mo_occ[:-1], mo_ret[1:]),
                   ('cash_vs_next_ret', mo_cash[:-1], mo_ret[1:]), ('zero_vs_same_ret', mo_zero, mo_ret),
                   ('zero_vs_next_ret', mo_zero[:-1], mo_ret[1:]), ('candmean_vs_next_ret', mo_cand[:-1], mo_ret[1:])]:
    print(f"CORR_MONTH n={len(x)} {lab} pearson={np.corrcoef(x,yv)[0,1]:.4f} spearman={spearman(x,yv):.4f}")
q1, q2 = np.percentile(mo_occ[:-1], [33.33, 66.67])
for lab, m in [('occ_low_tercile', mo_occ[:-1] <= q1), ('occ_mid_tercile', (mo_occ[:-1] > q1) & (mo_occ[:-1] <= q2)),
               ('occ_high_tercile', mo_occ[:-1] > q2)]:
    nr = mo_ret[1:][m]
    print(f"TERCILE {lab} n={int(m.sum())} occ_mean={mo_occ[:-1][m].mean():.4f} next_ret_med={np.median(nr):.4f} next_ret_mean={nr.mean():.4f} win_share={(nr>0).mean():.4f}")
print(f"TERCILE cuts q33={q1:.4f} q67={q2:.4f}")

# ---------- P2其余: 周t/随机/滚动/五线分半 (3056同法) ----------
def weekly_vals(curve_at_t, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = curve_at_t(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
curve_cold = res[0.005]['curve']
w_strat = weekly_vals(lambda t: curve_cold[t-s], s, e)
cum = np.cumprod(1+ew_new)
w_b = weekly_vals(lambda t: cum[t]/cum[s-1], s, e)
m = min(len(w_strat), len(w_b)); diff = w_strat[:m]-w_b[:m]
tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
print(f"WEEKLY NEW precise-adj n={m} excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")
rnd = stats(seeds, 0.005, s, e, cand_r)
print(f"RANDOM med={rnd['med']:.4f} p10={rnd['p10']:.4f} increment={res[0.005]['med']-rnd['med']:.4f}")
roll = [year_rows[y-2021]['term'] for y in range(2023, 2027)]
print(f"ROLL fixed-param cum2023-26={np.prod(roll):.4f} years={[f'{x:.4f}' for x in roll]}")
_, tr0, *_ = run(0, 0.005, s, e, cand); boot = bootstrap_p10(tr0, 0.005)
def five(med, a, b, p10, incr, bt): return [med > 1.44, a > 1 and b > 1, p10 > 1, incr > 0.2, bt > 1]
fl = five(res[0.005]['med'], seg1['med'], seg2['med'], res[0.005]['p10'], res[0.005]['med']-rnd['med'], boot)
print(f"FIVE full lines={fl} score={sum(fl)}/5 boot_p10={boot:.4f} seed0_trades={len(tr0)}")
half_med = {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    ch = cand_lists(s, e, univ=univ); chr_ = cand_lists(s, e, univ=univ, random=True)
    rh = stats(seeds, 0.005, s, e, ch); rr = stats(seeds, 0.005, s, e, chr_)
    ss1, ee1 = s, max(i for i, x in enumerate(days) if x <= '2023-12-31')
    ss2 = days.index(next(x for x in days if x >= '2024-01-01'))
    h1 = stats(seeds, 0.005, ss1, ee1, cand_lists(ss1, ee1, univ=univ))
    h2 = stats(seeds, 0.005, ss2, e, cand_lists(ss2, e, univ=univ))
    _, trh, *_ = run(0, 0.005, s, e, ch); bh = bootstrap_p10(trh, 0.005)
    lh = five(rh['med'], h1['med'], h2['med'], rh['p10'], rh['med']-rr['med'], bh)
    half_med[name] = rh['med']
    print(f"HALF {name} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} seg={h1['med']:.4f}/{h2['med']:.4f} random={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lh} score={sum(lh)}/5")
print(f"GATE full_med>=2:{res[0.005]['med']>=2} odd_med={half_med['odd']:.4f} even_med={half_med['even']:.4f} both_halves>=2:{all(v>=2 for v in half_med.values())} weekly_t_new={tstat:.4f}")
print("TRIALS configs=1 frozen definition, attribution only; no threshold scan, no slot/rule change")
print("formal_pass=0")
