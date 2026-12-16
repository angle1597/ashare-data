#!/usr/bin/env python3
"""5423 R3数据版差字段定位(续5403):9y中心0.9959 vs v2 1.2302、P4池中位133 vs 155/日。

只审计:逐字段对照两版面板(cache_full5_9y+bs_aligned_9y vs cache_full5_v2+bs_aligned_v2,
共同期2020-09-28..2026-12-08对齐),在panic>=50的78天上打印5403口径漏斗
(valid->非ST->价>=3->+r20有限->+amt20有限=U->U内vr有限->q20<=0.10->qv<=0.30->P4->次日可买),
再做单字段互换/修复反事实(P4中位/均值 + 中心格panic50/移动止盈3%终值,30种子,T+1口径同5403):
  base两版 / 9y截断到v2起点 / v2+9y的O|C|V单字段 / v2+9y全OHLCV /
  9y删去多出的价格填充格 / 两版量比NaN安全修复(zero: V缺失按0计入分子、分母计valid日;
  mean: 分母只计V有限日)。
5403量比原式:csV=cumsum(where(valid,V,0));V5/V60为窗口差分——valid且V=NaN的格子使
该股csV自此恒NaN,vr永久NaN(下称毒格),这是本项要验证的机制。
formal_pass=0;不选优、不救活、不改冻结、不推GitHub。
"""
import math
import numpy as np
from datetime import date

WORK = '/home/hatch/workspace/18w-work'
CAPITAL = 10000.0


def load(label):
    d = np.load(f'{WORK}/data/cache_full5_{label}.npz', allow_pickle=False)
    bs = np.load(f'{WORK}/bs_aligned_{label}.npz', allow_pickle=False)
    P = {k: d[k].astype(float) for k in 'OCHLV'}
    days = [str(x)[:10] for x in d['days']]
    syms = [str(s) for s in d['syms']]
    assert list(bs['days'].astype(str)) == days and list(bs['syms'].astype(str)) == syms
    return P, bs, days, syms


P9, bs9, days9, syms = load('9y')
Pv, bsv, daysv, symsv = load('v2')
S9, Sv = bs9['isST'].astype(bool), bsv['isST'].astype(bool)
i9 = {x: i for i, x in enumerate(days9)}
r9 = np.array([i9[x] for x in daysv])          # v2每一天在9y中的行号
print(f'9y {days9[0]}..{days9[-1]} T={len(days9)} N={len(syms)}; '
      f'v2 {daysv[0]}..{daysv[-1]} T={len(daysv)} N={len(symsv)}')
print(f'syms同序相同={syms == symsv}; v2的days是9y子集且无缺日={len(r9) == len(daysv)}')

# ---------- 共同期逐字段对照 ----------
C9, Cv = P9['C'][r9], Pv['C']
V9, Vv = P9['V'][r9], Pv['V']
extra = np.isfinite(C9) & ~np.isfinite(Cv)     # 9y有价、v2无价的格子
print('\nFIELD 共同期1500天逐字段(9y vs v2):')
for k in 'OCHLV':
    a, b = P9[k][r9], Pv[k]
    both = np.isfinite(a) & np.isfinite(b)
    ne = both & (a != b)
    print(f'  {k}: 9y有限={np.isfinite(a).sum()} v2有限={np.isfinite(b).sum()} '
          f'仅9y有限={(np.isfinite(a) & ~np.isfinite(b)).sum()} '
          f'仅v2有限={(~np.isfinite(a) & np.isfinite(b)).sum()} '
          f'同有限但不等={ne.sum()}')
diffC = np.isfinite(C9) & np.isfinite(Cv) & (np.abs(C9 / Cv - 1) > 0.01)
print(f'  C相对差>1%: {diffC.sum()}格, 涉及股票{diffC.any(0).sum()}只 '
      f'{[(syms[i], int(diffC[:, i].sum())) for i in np.where(diffC.any(0))[0]]}, '
      f'比值中位={np.median((C9 / Cv)[diffC]):.4f}')
print(f'  V同有限且都>0但不等={((V9 > 0) & (Vv > 0) & (V9 != Vv)).sum()}格; '
      f'V一零一正={(((V9 == 0) & (Vv > 0)) | ((Vv == 0) & (V9 > 0))).sum()}格')
print(f'  isST: 差异格={(S9[r9] != Sv).sum()} (9y均值={S9[r9].mean():.6f} v2均值={Sv.mean():.6f})')
for k in ('amt', 'close_bs'):
    a, b = bs9[k][r9], bsv[k]
    both = np.isfinite(a) & np.isfinite(b)
    print(f'  bs.{k}: 有限掩码差异格={(np.isfinite(a) != np.isfinite(b)).sum()} '
          f'同有限不等={(both & (a != b)).sum()} (5403未用bs.amt/close_bs,amt20由Cf*V自算)')
prevC = np.vstack([np.full((1, len(syms)), np.nan), C9[:-1]])
ex_prev = extra & np.isfinite(prevC)
print(f'  多出价格格(extra)={extra.sum()}格, 涉及{extra.any(0).sum()}只股票/'
      f'{(extra.sum(1) > 0).sum()}天, 单股最多{extra.sum(0).max()}格; '
      f'其中O=H=L=C占比={((P9["O"][r9][extra] == C9[extra]) & (P9["H"][r9][extra] == C9[extra]) & (P9["L"][r9][extra] == C9[extra])).mean():.4f}, '
      f'C=前一日9y收盘占比={(C9[ex_prev] == prevC[ex_prev]).mean():.4f} (n={ex_prev.sum()}), '
      f'V=0格={(extra & (V9 == 0)).sum()}, V=NaN格={(extra & ~np.isfinite(V9)).sum()}')
print(f'  C有限且V=NaN(毒格候选): 9y共同期={(np.isfinite(C9) & ~np.isfinite(V9)).sum()} '
      f'(其中在extra格上={(extra & ~np.isfinite(V9)).sum()}), v2={(np.isfinite(Cv) & ~np.isfinite(Vv)).sum()}')


# ---------- 5403口径面板/漏斗/中心格引擎 ----------
def panels(P, S, days, vr_fix=None):
    O, C, V = P['O'], P['C'], P['V']
    T, N = C.shape
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    Cf = C.copy()
    for t in range(1, T):
        m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
    R[~np.isfinite(R)] = 0; R[0] = 0
    valid = np.isfinite(C) & (np.abs(R) <= 0.25)
    LD = valid & (R <= -0.095)

    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
        out[w:] = cs[w:] - cs[:-w]; return out

    amt20 = rsum(np.where(traded, Cf * np.nan_to_num(V), 0.0), 20) / 20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
    if vr_fix is None:        # 5403原式:valid且V=NaN -> cumsum毒化
        src, den = np.where(valid, V, 0.0), valid.astype(float)
    elif vr_fix == 'zero':    # V缺失按0量计,分母计valid日
        src, den = np.where(valid & np.isfinite(V), V, 0.0), valid.astype(float)
    else:                     # 'mean':分母只计V有限日
        src = np.where(valid & np.isfinite(V), V, 0.0)
        den = (valid & np.isfinite(V)).astype(float)
    V5 = np.full_like(C, np.nan); V60 = np.full_like(C, np.nan)
    csV, cn = np.cumsum(src, axis=0), np.cumsum(den, axis=0)
    V5[5:] = (csV[5:] - csV[:-5]) / np.maximum(cn[5:] - cn[:-5], 1)
    V60[60:] = (csV[60:] - csV[:-60]) / np.maximum(cn[60:] - cn[:-60], 1)
    with np.errstate(invalid='ignore', divide='ignore'):
        vr = V5 / V60
    return dict(O=O, C=C, V=V, Cf=Cf, R=R, valid=valid, S=S, days=days,
                amt20=amt20, r20=r20, vr=vr, nDN=(LD & ~S & valid).sum(1))


def qrank(X, msk):
    out = np.full(len(X), np.nan)
    idx = np.where(msk & np.isfinite(X))[0]
    if len(idx):
        out[idx] = (np.argsort(np.argsort(X[idx])) + 0.5) / len(idx)
    return out


def pools_and_funnel(pn):
    days = pn['days']; didx = {x: i for i, x in enumerate(days)}
    s, e = didx['2021-01-04'], didx['2026-11-30']
    rows, G_P4, G_ALL, pdays = [], {}, {}, []
    for t in range(s, e):
        if pn['nDN'][t] < 50:
            continue
        pdays.append(days[t])
        base = pn['valid'][t] & ~pn['S'][t] & (pn['Cf'][t] >= 3)
        U = base & np.isfinite(pn['r20'][t]) & np.isfinite(pn['amt20'][t])
        q20, qv = qrank(pn['r20'][t], U), qrank(pn['vr'][t], U)
        p4 = U & (q20 <= 0.10) & (qv <= 0.30)
        buy = lambda m: [int(i) for i in np.where(m)[0] if np.isfinite(pn['O'][t + 1, i])]
        G_P4[t], G_ALL[t] = buy(p4), buy(U)
        rows.append([pn['valid'][t].sum(), (pn['valid'][t] & ~pn['S'][t]).sum(),
                     base.sum(), (base & np.isfinite(pn['r20'][t])).sum(),
                     (base & np.isfinite(pn['amt20'][t])).sum(), U.sum(),
                     (U & np.isfinite(pn['vr'][t])).sum(), (U & ~np.isfinite(pn['vr'][t])).sum(),
                     (U & (q20 <= 0.10)).sum(), (U & (qv <= 0.30)).sum(),
                     p4.sum(), len(G_P4[t]), pn['nDN'][t]])
    return np.array(rows, float), G_P4, G_ALL, pdays, s, e


STAGES = 'valid 非ST 价>=3 +r20有限 +amt20有限 U U内vr有限 U内vrNaN q20池 qv池 P4 次日可买 nDN'


def center(pn, G_P4, s, e):
    """中心格 panic>=50/移动止盈3%/30种子/T+1,同5403;返回统计与交易。"""
    O, C, Cf, R, valid, days = pn['O'], pn['C'], pn['Cf'], pn['R'], pn['valid'], pn['days']
    T = len(days); yrs = np.array([int(x[:4]) for x in days])

    def defer(x, i):
        while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
            x += 1
        return x if x < T and np.isfinite(C[x, i]) else None

    def exit_(en, i):
        last = min(en + 10, e); high = O[en, i]
        for dd in range(en, last + 1):
            if np.isfinite(C[dd, i]):
                high = max(high, C[dd, i])
                if C[dd, i] / high - 1 <= -0.03:
                    x = defer(en + 1 if dd == en else dd, i)
                    return x if x is not None else last
        return defer(last, i) or last

    def run(pool, seed0=0):
        runs = []
        for sd in range(30):
            rng = np.random.default_rng(seed0 + sd); free = s; tr = []
            for t in sorted(pool):
                en = t + 1
                if en < free or en >= e or not pool[t]:
                    continue
                i = int(rng.choice(pool[t])); x = min(exit_(en, i), e)
                if x <= en:
                    continue
                sh = int(CAPITAL // (O[en, i] * 100)) * 100
                f = sh * O[en, i] / CAPITAL if sh > 0 else 0.0
                if f <= 0:
                    continue
                tr.append((en, x, i, float(C[x, i] / O[en, i] - 1), float(f)))
                free = x + 1
            runs.append(tr)
        return runs

    def term(tr, cost, pred=None):
        eq = 1.0
        for en, x, i, r, f in tr:
            if pred is None or pred(yrs[en]):
                eq *= 1 + f * (r - cost)
        return eq

    def max_dd(tr, cost=0.005):
        eq = np.ones(e - s + 1); cap = 1.0; ti = 0; cur = None
        for t in range(s, e + 1):
            while ti < len(tr) and tr[ti][0] == t:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                (en, x, i, r, f), base = cur
                if t <= x:
                    eq[t - s] = base * (1 - f + f * Cf[t, i] / O[en, i])
                    if t == x:
                        cap = base * (1 + f * (r - cost)); eq[t - s] = cap; cur = None
                else:
                    cur = None; eq[t - s] = cap
            else:
                eq[t - s] = cap
        peak = np.maximum.accumulate(eq)
        return float((eq / np.maximum(peak, 1e-12) - 1).min())

    runs = run(G_P4)
    t05 = np.array([term(tr, 0.005) for tr in runs])
    med_run = runs[int(np.argsort(t05)[15])]
    wk = {}
    for en, x, i, r, f in med_run:
        y, m, dd = map(int, days[en].split('-'))
        k = date(y, m, dd).isocalendar()[:2]
        wk[k] = wk.get(k, 0.0) + math.log(max(1e-12, 1 + f * (r - 0.005)))
    wv = np.array(list(wk.values()))
    wt = float(wv.mean() / (wv.std(ddof=1) / np.sqrt(len(wv)))) if len(wv) > 1 else float('nan')
    st = dict(n=int(np.median([len(r) for r in runs])),
              med={c: float(np.median([term(tr, c) for tr in runs]))
                   for c in (0.0025, 0.005, 0.01)},
              p10=float(np.percentile(t05, 10)), p90=float(np.percentile(t05, 90)),
              dd=float(np.median([max_dd(tr) for tr in runs])),
              seg=[float(np.median([term(tr, 0.005, p) for tr in runs]))
                   for p in (lambda y: y <= 2023, lambda y: y >= 2024)],
              yr=[float(np.median([term(tr, 0.005, lambda y, yy=y: y == yy)
                                    for tr in runs])) for y in range(2021, 2027)],
              weeks=len(wv), wt=wt, runs=runs, run=run, term=term)
    return st


def evaluate(label, P, S, days, vr_fix=None, with_center=True):
    pn = panels(P, S, days, vr_fix)
    rows, G_P4, G_ALL, pdays, s, e = pools_and_funnel(pn)
    med = np.median(rows, 0)
    print(f'VAR {label}: panic天={len(pdays)} P4中位={med[10]:.0f} P4均值={rows[:, 10].mean():.2f} '
          f'U中位={med[5]:.0f} U内vrNaN中位={med[7]:.0f} qv池中位={med[9]:.0f}')
    st = None
    if with_center:
        st = center(pn, G_P4, s, e)
        print(f'  CENTER {label}: n中位={st["n"]} 终值中位@0.25/0.5/1% = '
              f'{st["med"][0.0025]:.4f}/{st["med"][0.005]:.4f}/{st["med"][0.01]:.4f} '
              f'p10={st["p10"]:.4f} p90={st["p90"]:.4f} maxDD中位={st["dd"]:.4f} '
              f'两段={st["seg"][0]:.4f}/{st["seg"][1]:.4f} '
              f'逐年={ "/".join(f"{v:.4f}" for v in st["yr"]) } 周t={st["wt"]:.2f}({st["weeks"]}周)')
    return pn, rows, pdays, st, G_ALL, s, e


print('\nFUNNEL panic>=50漏斗中位/日,列序:', STAGES)
pn9, rows9, pd9, st9, ALL9, s9, e9 = evaluate('9y base', P9, S9, days9)
print('  9y漏斗中位:', ' '.join(f'{v:.1f}' for v in np.median(rows9, 0)))
pnv, rowsv, pdv, stv, ALLv, sv, ev = evaluate('v2 base', Pv, Sv, daysv)
print('  v2漏斗中位:', ' '.join(f'{v:.1f}' for v in np.median(rowsv, 0)))
print(f'  panic日期两版相同={pd9 == pdv} (各{len(pd9)}天); amt20有限格/日中位: '
      f'9y={np.median(np.isfinite(pn9["amt20"]).sum(1)):.0f} v2={np.median(np.isfinite(pnv["amt20"]).sum(1)):.0f} (全3446,amt门无筛选作用)')

# 毒化进程:valid且V=NaN累计涉及股票数 / 当日vr有限数
for pn, label in ((pn9, '9y'), (pnv, 'v2')):
    poison = pn['valid'] & ~np.isfinite(pn['V'])
    cum = np.maximum.accumulate(poison, axis=0)
    didx = {x: i for i, x in enumerate(pn['days'])}
    snap = []
    for dt in ('2021-01-04', '2023-01-03', '2026-11-30'):
        t = didx[dt]
        snap.append(f'{dt}:毒格累计{poison[:t + 1].sum()}格/涉及{cum[t].sum()}只/vr有限{np.isfinite(pn["vr"][t]).sum()}只')
    print(f'POISON {label}: ' + '; '.join(snap) +
          f'; 毒格isST占比={pn["S"][poison].mean():.3f} Cf<3占比={(pn["Cf"][poison] < 3).mean():.3f}')

# 对照组(同5403:同panic日全宇宙随机,种子1000+sd),仅base两版
for label, st, G_ALL in (('9y base', st9, ALL9), ('v2 base', stv, ALLv)):
    ctrl = st['run'](G_ALL, seed0=1000)
    ct = np.array([st['term'](tr, 0.005) for tr in ctrl])
    print(f'CONTROL {label}: 随机ALL终值中位@0.5%={np.median(ct):.4f} '
          f'p10={np.percentile(ct, 10):.4f} p90={np.percentile(ct, 90):.4f} '
          f'n中位={int(np.median([len(r) for r in ctrl]))} 差值中位={st["med"][0.005] - np.median(ct):.4f}')

print('\nCOUNTERFACTUAL 单字段互换/修复(只看P4池与中心终值):')
evaluate('9y截断到v2起点2020-09-28', {k: v[r9[0]:] for k, v in P9.items()},
         S9[r9[0]:], days9[r9[0]:], with_center=False)
for k in 'OCV':
    P = {kk: vv.copy() for kk, vv in Pv.items()}; P[k] = P9[k][r9]
    evaluate(f'v2+9y的{k}单字段', P, Sv, daysv, with_center=(k == 'C'))
evaluate('v2+9y全OHLCV', {k: P9[k][r9] for k in 'OCHLV'}, Sv, daysv, with_center=False)
P9x = {k: v.copy() for k, v in P9.items()}      # 9y删extra价格格(OHLC置NaN,V不动)
for k in 'OCHL':
    a = P9x[k][r9]; a[extra] = np.nan; P9x[k][r9] = a
_, rowsx, _, stx, *_ = evaluate('9y删extra价格格', P9x, S9, days9)
_, rows9z, _, st9z, *_ = evaluate('9y量比修复zero', P9, S9, days9, vr_fix='zero')
_, rows9m, _, st9m, *_ = evaluate('9y量比修复mean', P9, S9, days9, vr_fix='mean')
evaluate('v2量比修复zero', Pv, Sv, daysv, vr_fix='zero')
evaluate('v2量比修复mean', Pv, Sv, daysv, vr_fix='mean')

# ---------- 断言:复现5403 + 机制闭环 ----------
assert np.median(rows9[:, 10]) == 133 and np.median(rowsv[:, 10]) == 155
assert abs(st9['med'][0.005] - 0.9959) < 5e-5 and abs(stv['med'][0.005] - 1.2302) < 5e-5
assert pd9 == pdv and (S9[r9] == Sv).all() and syms == symsv
assert np.median(rowsx[:, 10]) == 155 and np.median(rows9z[:, 10]) == 155 \
    and np.median(rows9m[:, 10]) == 155
print('\nASSERT OK: base复现5403(P4中位133/155,中心0.9959/1.2302);'
      '删extra格或量比NaN安全修复后9y P4中位均回到155')
print('formal_pass=0')
print('DONE 5423')
