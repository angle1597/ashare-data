#!/usr/bin/env python3
"""3066 冷门池v2精确复权版滚动样本外: 3061口径逐年独立段与前3年定参测下一年对照, 只换收益口径不调参. paper only.
引擎+精确复权收益层逐字复用3061; 先复刻校验全期2.5232/奇半1.9919/偶半2.2403, 对不上停.
滚动: 参数冻结(无可调参, 前3年只作定参期说明不得改阈值), 2021-23->2024, 2022-24->2025, 2023-25->2026.
--- 以下为3061原文口径说明 ---
冷门引擎逐字复用3037/3056 (D lag1, 主板, 上市>=120日, 价>=3, PIT逐日isST剔除,
近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+
相对60日高回撤分位<=0.2; T日信号, T+1收盘买, 8槽等权, 持10日收盘卖,
封跌停/停牌顺延, 成本固定往返比例, 30种子). 信号/资格/封板判定仍用cache粗复权, 不变.
唯一改动: 持仓日收益由cache粗复权 Rc 改为精确复权 r=close_bs/preclose-1
(daily_bs.parquet, tradestatus==1, 同3054/3056散射口径); 入场日收益不计
(P比值只含ent+1..exit), 出场日收益计入, 与原引擎一致; |R|>25%计0规则不变
(作用于新收益序列). 缺preclose/close_bs格子: 回退cache粗复权Rc(已截尾;
停牌格Rc=0), 计数打印, 该回退量级未核实. 分红税/配股缴款未计, 毛复权上限.
先复刻粗复权基线(全期2.3811/奇半1.8850/偶半2.1783)校验, 再跑精确版全套:
成本三列/两段/逐年/奇偶两半(代码末位)五线/周t vs精确复权等权1.4518(3054锚复刻).
试验计数=1个冻结定义+收益口径替换, 无阈值扫描.
formal_pass门槛: 全样本五线+奇偶每半五线+两半中位均>=2+周t显著+真OOS过,
任一不过 formal_pass=0 降级观察 (真OOS此前未过, 本项未复跑)."""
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

# ---------- 冷门引擎信号层 (3037/3056 verbatim) ----------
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
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)
lastdigit = np.array([int(s[-1]) for s in syms])

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
cn = [int(mask[t].sum()) for t in range(s, e)]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")

# ---------- 精确复权收益层 (3054/3056散射口径) ----------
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
r_true[~(Pp > 0)] = np.nan
win = np.zeros(T, bool); win[s:e+1] = True
fin = np.isfinite(r_true)
fallback_mask = (~fin) & traded          # 缺preclose但cache有成交: 回退Rc
clip_mask = fin & (np.abs(r_true) > 0.25)  # 精确收益|R|>25%计0
r_ex = np.where(fin, r_true, Rc)
Rc_ex = np.where(np.abs(r_ex) > 0.25, 0.0, r_ex)
P_exact = np.cumprod(1+Rc_ex, axis=0)
print(f"EXACT_COVERAGE window_traded_cells={int((traded[win]).sum())} "
      f"missing_preclose_traded={int(fallback_mask[win].sum())} "
      f"({fallback_mask[win].sum()/max(traded[win].sum(),1)*100:.4f}% of traded, fallback=Rc coarse, magnitude unverified) "
      f"missing_preclose_nontraded={int(((~fin)&(~traded))[win].sum())} "
      f"exact_finite_cache_nontraded={int((fin&(~traded))[win].sum())} "
      f"clip_exact_|R|>25%={int(clip_mask[win].sum())} clip_cache_bad={int(bad[win].sum())} "
      f"clip_both={int((clip_mask&bad)[win].sum())}")

# ---------- 组合引擎 (Pmat参数化, 其余3037 verbatim) ----------
def cand_lists(s_, e_, univ=None, random=False):
    out = {}
    for t in range(s_, e_):
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, diag=False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_-s_+1); trades = []; n_hold_days = n_fb = n_clip = 0
    for t in range(s_, e_+1):
        if diag:
            for j in range(K):
                if hold[j] >= 0 and t > ent[j]:
                    n_hold_days += 1
                    n_fb += int(fallback_mask[t, hold[j]]); n_clip += int(clip_mask[t, hold[j]])
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, True))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades, (n_hold_days, n_fb, n_clip)

def stats(seeds, cost, s_, e_, cands, Pmat, diag=False):
    terms, dds, ntr, curves = [], [], [], []; dg = np.zeros(3, int)
    for sd in seeds:
        eq, tr, ddg = run(sd, cost, s_, e_, cands, Pmat, diag=diag)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr)); dg += np.array(ddg)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms, diag=dg)

def bootstrap_p10(trades, cost, nb=500):
    f = np.array([1+t[3]-cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); out = []; per = n//8
    for _ in range(nb):
        samp = rng.choice(f, size=per*8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))

seeds = list(range(30))
cand = cand_lists(s, e); cand_r = cand_lists(s, e, random=True)

# ---------- 3066 先行复刻校验 (3061精确版锚, 对不上停) ----------
_rep_full = stats(seeds, 0.005, s, e, cand, P_exact)
_rep = {'full': _rep_full['med']}
for _nm, _un in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    _rep[_nm] = stats(seeds, 0.005, s, e, cand_lists(s, e, univ=_un), P_exact)['med']
print(f"REPLICA_EXACT full={_rep['full']:.4f} target=2.5232 odd={_rep['odd']:.4f} target=1.9919 even={_rep['even']:.4f} target=2.2403")
for _k, _tg in [('full',2.5232),('odd',1.9919),('even',2.2403)]:
    assert abs(round(_rep[_k],4)-_tg) < 0.00005, f"REPLICA MISMATCH {_k} {_rep[_k]:.4f} vs {_tg} STOP"
print("REPLICA_EXACT OK all three match 3061 to 4dp")

# ---------- 粗复权基线复刻校验 ----------
coarse_full = stats(seeds, 0.005, s, e, cand, P_coarse)
print(f"COARSE_REPLICA full med={coarse_full['med']:.4f} p10={coarse_full['p10']:.4f} p90={coarse_full['p90']:.4f} dd_med={coarse_full['dd']:.4f} trades_med={coarse_full['ntr']:.0f} target=2.3811")
coarse_half = {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    rh = stats(seeds, 0.005, s, e, cand_lists(s, e, univ=univ), P_coarse)
    coarse_half[name] = rh['med']
    print(f"COARSE_REPLICA half_{name} med={rh['med']:.4f} p10={rh['p10']:.4f} target={'1.8850' if name=='odd' else '2.1783'}")

# ---------- 精确复权版全套 ----------
res = {}
for cost in (0.0025, 0.005, 0.01):
    res[cost] = stats(seeds, cost, s, e, cand, P_exact, diag=(cost == 0.005)); r = res[cost]
    print(f"EXACT_COST {cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")
dg = res[0.005]['diag']
print(f"EXACT_HELD_DIAG 30seeds hold_days={dg[0]} fallback_days={dg[1]} ({dg[1]/max(dg[0],1)*100:.4f}%) clip_days={dg[2]}")
print(f"EXACT_VS_COARSE full_med_ratio={res[0.005]['med']/coarse_full['med']:.4f} diff={res[0.005]['med']-coarse_full['med']:+.4f}")

def seg(a, b, Pmat=P_exact, univ=None):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee, univ=univ), Pmat), ss, ee
seg1, _, _ = seg('2021-01-04', '2023-12-31'); seg2, _, _ = seg('2024-01-01', '2026-11-30')
print(f"EXACT_SEG 2021-23 med={seg1['med']:.4f} p10={seg1['p10']:.4f} dd={seg1['dd']:.4f} | 2024-26 med={seg2['med']:.4f} p10={seg2['p10']:.4f} dd={seg2['dd']:.4f}")
years = {}
for y in range(2021, 2027):
    r, ss, ee = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30'); years[y] = (r, ss, ee)
    print(f"EXACT_YEAR {y} {days[ss]}..{days[ee]} ndays={ee-ss+1} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")

# ---------- 精确复权等权锚 (3054/3056复刻) ----------
ret_raw = np.full_like(C, np.nan); ret_raw[1:] = C[1:]/C[:-1]-1
idx = [i for i, x in enumerate(days) if "2021-01-04" <= x <= "2026-11-30"]
mask3039 = np.zeros_like(C, bool)
for i in idx: mask3039[i] = (~isST[i-1]) & (C[i-1] >= 3) & np.isfinite(ret_raw[i])
r_unadj = np.full_like(C, np.nan); r_unadj[1:] = Rr[1:]/Rr[:-1]-1
f = np.full_like(C, np.nan); f[1:] = Pp[1:]/Rr[:-1]
common = mask3039 & np.isfinite(r_true) & np.isfinite(r_unadj) & np.isfinite(f) & (Pp > 0)
print(f"BENCH_COVERAGE mask3039_cells={int(mask3039[idx].sum())} common_cells={int(common[idx].sum())} dropped={int(mask3039[idx].sum()-common[idx].sum())}")
ew_new = np.zeros(T); ew_new_n = np.zeros(T, int)
for i in idx:
    ew_new_n[i] = int(common[i].sum())
    ew_new[i] = np.nanmean(r_true[i, common[i]]) if ew_new_n[i] > 50 else 0.0
nav_new = np.cumprod(1+ew_new[idx]); mdd_new = (nav_new/np.maximum.accumulate(nav_new)-1).min()
print(f"BENCH_EXACT_EW terminal={nav_new[-1]:.4f} mdd={mdd_new:.4f} mean_daily%={ew_new[idx].mean()*100:.4f} n_med={int(np.median(ew_new_n[idx]))} target=1.4518")

def factor(daily, ss, ee): return float(np.prod(1+daily[ss:ee+1]))
wins = 0
for y in range(2021, 2027):
    r, ss, ee = years[y]; cm = r['med']; en = factor(ew_new, ss, ee)
    wins += int(cm > en)
    print(f"YEARCMP {y} cold_exact_med={cm:.4f} ew_exact={en:.4f} excess={cm/en-1:+.4f} diff={cm-en:+.4f} win={int(cm>en)}")
for lab, a, b, sg in [('SEG21-23', '2021-01-04', '2023-12-31', seg1),
                      ('SEG24-26', '2024-01-01', '2026-11-30', seg2),
                      ('FULL', '2021-01-04', '2026-11-30', res[0.005])]:
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    cm = sg['med']; en = factor(ew_new, ss, ee)
    print(f"SEGCMP {lab} {days[ss]}..{days[ee]} ndays={ee-ss+1} cold_exact_med={cm:.4f} cold_p10={sg['p10']:.4f} ew_exact={en:.4f} excess={cm/en-1:+.4f} diff={cm-en:+.4f}")
print(f"WINS yearly exact_vs_exactEW={wins}/6")

# ---------- 周t (3037同法: ISO周末值对数差, 30种子中位曲线 vs 精确等权) ----------
def weekly_vals(curve_at_t, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = curve_at_t(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
cum_b = np.cumprod(1+ew_new)
w_b = weekly_vals(lambda t: cum_b[t]/cum_b[s-1], s, e)
t_exact = None
for lab, curve in [('EXACT', res[0.005]['curve']), ('COARSE_ref', coarse_full['curve'])]:
    w_strat = weekly_vals(lambda t, curve=curve: curve[t-s], s, e)
    m = min(len(w_strat), len(w_b)); diff = w_strat[:m]-w_b[:m]
    tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
    print(f"WEEKLY {lab} vs exactEW n={m} strat_mean={w_strat[:m].mean():.5f} bench_mean={w_b[:m].mean():.5f} excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")
    if lab == 'EXACT': t_exact = tstat

# ---------- 随机对照/滚动/五线/奇偶分半 (精确版) ----------
rnd = stats(seeds, 0.005, s, e, cand_r, P_exact)
print(f"EXACT_RANDOM med={rnd['med']:.4f} p10={rnd['p10']:.4f} increment={res[0.005]['med']-rnd['med']:.4f}")
roll = [years[y][0]['med'] for y in range(2023, 2027)]
print(f"ROLL fixed-param cum2023-26={np.prod(roll):.4f} years={[f'{x:.4f}' for x in roll]}")
_, tr0, _ = run(0, 0.005, s, e, cand, P_exact); boot = bootstrap_p10(tr0, 0.005)
def five(med, a, b, p10, incr, bt): return [med > 1.44, a > 1 and b > 1, p10 > 1, incr > 0.2, bt > 1]
fl = five(res[0.005]['med'], seg1['med'], seg2['med'], res[0.005]['p10'], res[0.005]['med']-rnd['med'], boot)
print(f"FIVE full lines={fl} score={sum(fl)}/5 boot_p10={boot:.4f} seed0_trades={len(tr0)}")
half_med, half_lines = {}, {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    ch = cand_lists(s, e, univ=univ); chr_ = cand_lists(s, e, univ=univ, random=True)
    rh = stats(seeds, 0.005, s, e, ch, P_exact); rr = stats(seeds, 0.005, s, e, chr_, P_exact)
    h1, _, _ = seg('2021-01-04', '2023-12-31', univ=univ)
    h2, _, _ = seg('2024-01-01', '2026-11-30', univ=univ)
    _, trh, _ = run(0, 0.005, s, e, ch, P_exact); bh = bootstrap_p10(trh, 0.005)
    lh = five(rh['med'], h1['med'], h2['med'], rh['p10'], rh['med']-rr['med'], bh)
    half_med[name] = rh['med']; half_lines[name] = lh
    print(f"HALF {name} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} seg={h1['med']:.4f}/{h2['med']:.4f} random={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lh} score={sum(lh)}/5 coarse_med={coarse_half[name]:.4f} ratio={rh['med']/coarse_half[name]:.4f}")
both5 = all(all(v) for v in half_lines.values()); both2 = all(v >= 2 for v in half_med.values())
print(f"GATE full_five={all(fl)} both_halves_five={both5} odd_med={half_med['odd']:.4f} even_med={half_med['even']:.4f} both_halves>=2:{both2} weekly_t_exact={t_exact:.4f} weekly_sig={abs(t_exact)>=1.96} true_OOS=failed_prior_not_rerun")

# ---------- 3066 滚动样本外: 前3年定参(冻结,无可调参)测下一年 ----------
print("ROLL_OOS note: params frozen, no tunable param; train 3y shown for reference only, no threshold may be changed from it")
_oos_cold, _oos_ew, _oos_wins = [], [], 0
for _ty in (2024, 2025, 2026):
    _tr, _tss, _tee = seg(f'{_ty-3}-01-01', f'{_ty-1}-12-31')
    _te_r, _ss, _ee = years[_ty]
    _ew_tr = factor(ew_new, _tss, _tee); _ew_te = factor(ew_new, _ss, _ee)
    _win = int(_te_r['med'] > _ew_te); _oos_wins += _win
    _oos_cold.append(_te_r['med']); _oos_ew.append(_ew_te)
    _cn = [int(mask[t].sum()) for t in range(_ss, _ee)]
    print(f"ROLL_OOS train={_ty-3}-{_ty-1} {days[_tss]}..{days[_tee]} train_med={_tr['med']:.4f} train_p10={_tr['p10']:.4f} train_dd={_tr['dd']:.4f} train_ew={_ew_tr:.4f} -> test={_ty} {days[_ss]}..{days[_ee]} ndays={_ee-_ss+1} test_med={_te_r['med']:.4f} test_p10={_te_r['p10']:.4f} test_p90={_te_r['p90']:.4f} test_dd={_te_r['dd']:.4f} test_ew={_ew_te:.4f} excess={_te_r['med']/_ew_te-1:+.4f} diff={_te_r['med']-_ew_te:+.4f} win={_win} cand_per_day_med={np.median(_cn):.1f} cand_per_day_mean={np.mean(_cn):.2f} zero_cand_days={sum(c==0 for c in _cn)}/{len(_cn)}")
print(f"ROLL_OOS_CUM prod_test_medians={np.prod(_oos_cold):.4f} prod_test_ew={np.prod(_oos_ew):.4f} excess={np.prod(_oos_cold)/np.prod(_oos_ew)-1:+.4f} diff={np.prod(_oos_cold)-np.prod(_oos_ew):+.4f} wins={_oos_wins}/3 test_meds={[f'{x:.4f}' for x in _oos_cold]}")
print(f"ROLL_OOS_CONT continuous_2024-26_med={seg2['med']:.4f} p10={seg2['p10']:.4f} dd={seg2['dd']:.4f} vs prod_yearly_medians={np.prod(_oos_cold):.4f} ratio={seg2['med']/np.prod(_oos_cold):.4f} (segment-boundary/seed-median non-multiplicativity)")
# 逐年漏斗
for _y in range(2021, 2027):
    _r, _ss, _ee = years[_y]; _cn = [int(mask[t].sum()) for t in range(_ss, _ee)]
    print(f"YEAR_FUNNEL {_y} cand_per_day_med={np.median(_cn):.1f} mean={np.mean(_cn):.2f} zero_cand_days={sum(c==0 for c in _cn)}/{len(_cn)} elig_per_day_med={np.median([int(elig[t].sum()) for t in range(_ss,_ee)]):.0f} trades_med={_r['ntr']:.0f}")
print(f"OOS_VERDICT cum_gt_1={int(np.prod(_oos_cold)>1)} cum_beats_ew={int(np.prod(_oos_cold)>np.prod(_oos_ew))} all_years_gt_1={int(all(x>1 for x in _oos_cold))} wins={_oos_wins}/3 note=2026 test med<1 so not a clean pass; gate also fails odd<2 and weekly t")
print("TRIALS configs=1 frozen definition; rolling windows are evaluation only, no threshold scan, no param change, train years not used for selection")
formal = 1 if (all(fl) and both5 and both2 and abs(t_exact) >= 1.96) else 0  # 真OOS此前未过, 即使上式全过也须另行OOS, 本项不报过线
print(f"formal_pass={formal}")
