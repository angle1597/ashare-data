#!/usr/bin/env python3
"""5265 R1池内分流参数邻域: 阈值±20%九宫格 (只本地, 纸面).
R1冻结定义 (43号预注册, topic-pool-split-tradable.md): S9主格A =
 周五收盘定池 lu40>=6 且 ret20>=0 (BASE: 主板含退市/真实时点isST/价>=3/入场日不涨停),
 t+1涨停分流 (R[t+1]>=0.095, ST当日0.048), t+2开盘买 (封涨停/封跌停/无开盘跳过, 100股取整, 1万),
 入场后第5交易日收盘卖 (出场顺延), 成本0.5%, 种子0-29单票轮换篮子.
九宫格两轴: X=lu40阈值 6*[0.8,1,1.2]=[4.8,6.0,7.2] (整数计数实际生效>=5/6/8);
 Y=t+1分流阈值*[0.8,1,1.2] (非ST 0.076/0.095/0.114, ST 0.0384/0.048/0.0576).
 ret20>=0 冻结不缩放 (0的±20%恒为0, 退化, 不作轴).
试验数: 九宫格=9组参数 (中心格为原R1复现, 新增8组); 历史累计口径未核实, 不编.
引擎口径逐项照43_pool_split_tradable.py. SHA门+中心格复现门, 不符即停.
"""
import hashlib
import numpy as np
from datetime import datetime

WORK = '/home/hatch/workspace/18w-work'
CAPITAL = 10_000.0
COST = 0.005

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

assert _sha(f'{WORK}/data/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert _sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED')

d = np.load(f'{WORK}/data/cache_full5_v2.npz', allow_pickle=False)
O, C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
assert main.all()
print(f'v2 universe T={T} N={N} {days[0]}..{days[-1]} main-board all, delisted incl, PIT isST')

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = [i for i, x in enumerate(days) if x == '2021-01-04'][0]
LAST = T - 1

fri = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
entries = [t for t in fri if t >= 250 and t + 20 < T]
W = len(entries); ent = np.array(entries)
print(f'entries W={W} {days[entries[0]]}..{days[entries[-1]]} (Fridays)')

lu40 = np.zeros((W, N), dtype=np.int32); ret20 = np.full((W, N), np.nan)
for w in range(W):
    f = entries[w]
    thr = np.where(isST[f-40:f, :], 0.048, 0.095)
    lu40[w] = (R[f-40:f, :] >= thr).sum(axis=0)
    ret20[w] = Cf[f] / Cf[f-20] - 1
buyable_base = np.zeros((W, N), dtype=bool)
for w in range(W):
    f = entries[w]
    buyable_base[w] = np.isfinite(C[f]) & np.isfinite(C[f+10]) & (C[f] >= 3) & (~isST[f])
BASE = buyable_base & (R[ent, :] < 0.095)
print(f'FUNNEL BASE n={int(BASE.sum())}')
assert int(BASE.sum()) == 687993

jdx = np.arange(N)
def defer_close(ex, limit=60):
    ex = ex.copy()
    for _ in range(limit):
        bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
        if not bad.any(): break
        ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
    return ex, np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)

def build(pool, thr_scale):
    """pool (W,N); t+1分流阈值按thr_scale缩放; t+2开盘买, en+5收盘卖."""
    thr1 = np.where(isST[ent+1, :], 0.048, 0.095) * thr_scale
    SIG = pool & np.isfinite(C[ent+1, :]) & (R[ent+1, :] >= thr1)
    trades_by_day = {}; n_sig = n_noopen = n_limdown = n_limup = n_lot0 = n_exitvoid = 0
    for w, t in enumerate(entries):
        sig = np.where(SIG[w])[0]; n_sig += len(sig); en = t + 2
        if len(sig) == 0:
            trades_by_day[t] = []; continue
        o = O[en]; rel = o / C[t+1] - 1
        entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
        n_noopen += int(np.sum(~np.isfinite(o[sig])))
        n_limdown += int(np.sum(np.isfinite(o[sig]) & (rel[sig] <= -0.095)))
        n_limup += int(np.sum(np.isfinite(o[sig]) & (rel[sig] >= 0.095)))  # 封涨停开盘不可买
        ex, ok_c = defer_close(np.full(N, en + 5, dtype=np.int32))
        ok = ok_c & entry_ok
        n_exitvoid += int(np.sum(entry_ok[sig] & ~ok[sig]))
        lst = []
        for i in sig:
            if not ok[i]: continue
            ep = O[en, i]
            sh = int(CAPITAL // (ep * 100)) * 100
            if sh <= 0:
                n_lot0 += 1; continue
            lst.append(dict(en=int(en), ex=int(ex[i]), i=int(i), sym=syms[i],
                            f=float(sh * ep / CAPITAL), r_entry=float(C[ex[i], i] / ep - 1),
                            yr=int(yrs[t])))
        trades_by_day[t] = lst
    return trades_by_day, dict(n_sig=n_sig, n_noopen=n_noopen, n_limdown=n_limdown,
                               n_limup_sealed=n_limup, n_lot0=n_lot0, n_exitvoid=n_exitvoid,
                               n_ev=sum(len(v) for v in trades_by_day.values()))

def run_basket(cand, seed, cost=COST):
    rng = np.random.default_rng(seed); taken = []; free = entries[0]
    for t in entries:
        if t + 2 < free or t + 2 > LAST: continue
        cands = cand.get(t, [])
        if not cands: continue
        tr = dict(cands[int(rng.integers(len(cands)))])
        assert tr['ex'] > tr['en']  # T+1可执行
        taken.append(tr); free = tr['ex'] + 1
    cap = 1.0; eq = [1.0]
    for tr in taken:
        cap *= 1 + tr['f'] * (tr['r_entry'] - cost); eq.append(cap)
    eq = np.array(eq); peak = np.maximum.accumulate(eq)
    return dict(terminal=float(cap), trades=taken,
                max_dd=float((eq / np.maximum(peak, 1e-12) - 1).min()))

def seg_med(runs, mask, cost=COST):
    vals = []
    for r in runs:
        fac = [1 + t['f'] * (t['r_entry'] - cost) for t in r['trades'] if mask(t['yr'])]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    return float(np.nanmedian(vals)) if np.isfinite(vals).any() else float('nan')

results = {}
for lu_thr in (4.8, 6.0, 7.2):
    pool = BASE & (lu40 >= lu_thr) & np.isfinite(ret20) & (ret20 >= 0)
    for ts in (0.8, 1.0, 1.2):
        cand, fun = build(pool, ts)
        runs = [run_basket(cand, sd) for sd in range(30)]
        terms = np.array([r['terminal'] for r in runs])
        med = float(np.median(terms)); p10 = float(np.percentile(terms, 10)); p90 = float(np.percentile(terms, 90))
        s1 = seg_med(runs, lambda y: y <= 2023); s2 = seg_med(runs, lambda y: y >= 2024)
        ntr = int(np.median([len(r['trades']) for r in runs]))
        mdd = float(np.median([r['max_dd'] for r in runs]))
        key = (lu_thr, ts)
        results[key] = dict(pool_n=int(pool.sum()), fun=fun, med=med, p10=p10, p90=p90,
                            s1=s1, s2=s2, ntr=ntr, mdd=mdd, runs=runs, cand=cand, pool=pool)
        print(f'CELL lu40>={lu_thr} (eff>={int(np.ceil(lu_thr))}) thr_scale={ts}: pool={int(pool.sum())} '
              f'sig={fun["n_sig"]} sealed_limup_skip={fun["n_limup_sealed"]} noopen={fun["n_noopen"]} '
              f'limdown={fun["n_limdown"]} lot0={fun["n_lot0"]} exitvoid={fun["n_exitvoid"]} buyable_ev={fun["n_ev"]} '
              f'basket_n_med={ntr} term_med={med:.4f} p10={p10:.4f} p90={p90:.4f} '
              f'seg21-23={s1:.4f} seg24-26={s2:.4f} maxDD_med={mdd:.4f}')

# 中心格复现门 vs 43号: S9 n=7923, t+1LU信号717, 可买647, 中位0.0037, 两段0.0396/0.0954
c = results[(6.0, 1.0)]
assert c['pool_n'] == 7923 and c['fun']['n_sig'] == 717 and c['fun']['n_ev'] == 647, c
assert abs(c['med'] - 0.0037) < 0.0005 and abs(c['s1'] - 0.0396) < 0.001 and abs(c['s2'] - 0.0954) < 0.001
print(f"REPRO CENTER PASSED pool=7923 sig=717 buyable=647 med={c['med']:.4f} seg={c['s1']:.4f}/{c['s2']:.4f} (43号 0.0037, 0.0396/0.0954)")

# 中心格成本三列 + 逐年 + 按周(单票周频, 按笔) t + 随机对照(同池无t+1过滤)
for cst in (0.0025, 0.005, 0.01):
    runs_c = [run_basket(c['cand'], sd, cst) for sd in range(30)]
    print(f'CENTER cost={cst:.2%} term_med={np.median([r["terminal"] for r in runs_c]):.4f} '
          f'seg={seg_med(runs_c, lambda y: y<=2023, cst):.4f}/{seg_med(runs_c, lambda y: y>=2024, cst):.4f}')
for y in range(2021, 2027):
    print(f'CENTER year {y}: seg_med={seg_med(c["runs"], lambda yy, y=y: yy == y):.4f}')
med_run = c['runs'][int(np.argsort([r['terminal'] for r in c['runs']])[15])]
net = np.array([t['f'] * (t['r_entry'] - COST) for t in med_run['trades']])
tstat = float(net.mean() / (net.std(ddof=1) / np.sqrt(len(net)))) if len(net) > 1 else float('nan')
print(f'CENTER median-seed trades={len(net)} weekly(single-stock) net mean={net.mean():.4f} t={tstat:.4f}')

# 随机对照: 同S9池无t+1过滤, 同t+2开盘/en+5收盘 (照43 build_control)
cand_ctrl = {}
for w, t in enumerate(entries):
    en = t + 2; sig = np.where(c['pool'][w])[0]
    if len(sig) == 0:
        cand_ctrl[t] = []; continue
    o = O[en]; rel = o / C[t+1] - 1
    entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
    ex, ok_c = defer_close(np.full(N, en + 5, dtype=np.int32)); ok = ok_c & entry_ok
    lst = []
    for i in sig:
        if not ok[i]: continue
        ep = O[en, i]; sh = int(CAPITAL // (ep * 100)) * 100
        if sh <= 0: continue
        lst.append(dict(en=int(en), ex=int(ex[i]), i=int(i), sym=syms[i],
                        f=float(sh * ep / CAPITAL), r_entry=float(C[ex[i], i] / ep - 1), yr=int(yrs[t])))
    cand_ctrl[t] = lst
runs_ctrl = [run_basket(cand_ctrl, 1000 + sd) for sd in range(30)]
ctrl_med = float(np.median([r['terminal'] for r in runs_ctrl]))
print(f'CONTROL same-pool random no-t1-filter term_med={ctrl_med:.4f} '
      f'seg={seg_med(runs_ctrl, lambda y: y<=2023):.4f}/{seg_med(runs_ctrl, lambda y: y>=2024):.4f} '
      f'center_minus_ctrl={c["med"]-ctrl_med:.4f} (差值t未核实)')

# 五线必要条件筛查: 中位>1.44 且 两段均>1 且 p10>1 (任一格满足才须续跑随机增量/重抽+奇偶分半)
suspects = [k for k, v in results.items()
            if v['med'] > 1.44 and v['s1'] > 1 and v['s2'] > 1 and v['p10'] > 1.0]
print(f'FIVE-LINE NECESSARY-CONDITION SUSPECTS: {suspects} (空=无格看似过线, 无须奇偶分半)')
assert suspects == []
best = max((kv for kv in results.items() if kv[1]['fun']['n_sig'] > 0), key=lambda kv: kv[1]['med'])  # 空信号格终值1.0为不交易, 不算最佳
print(f'BEST CELL lu40>={best[0][0]} thr_scale={best[0][1]} term_med={best[1]["med"]:.4f} '
      f'seg={best[1]["s1"]:.4f}/{best[1]["s2"]:.4f}')
print('TRIALS: nine-grid=9 parameter sets (center=original R1 replication, 8 new); cumulative historical trials 未核实')
print('formal_pass=0')
print('DONE 5265')
