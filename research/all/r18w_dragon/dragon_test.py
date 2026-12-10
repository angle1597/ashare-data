"""龙头/打板/情绪周期战法检验（主板，日线，无前视）。
信号在 t 日收盘计算；入场：
  open : t+1 开盘买，且 O[t+1] < C[t]*1.095（开盘未达涨停）
  close: t 日收盘买（仅当 t 日未封涨停，即 r_t < 9.5%）
卖出：持3日 / 持5日 => 以入场日为第1天，第h天收盘卖（open: C[t+h]；close: C[t+h]）。
对照：同一入场日、同一入场方式下，全体可买主板股（价≥3）等权平均。
剔除：信号日前5日~出场日间任一日|涨跌|>25% 的样本（数据异常/复权跳空）。
"""
import numpy as np, json, sys
from collections import defaultdict
d = np.load('/workspace/work/ashare/cache/full5.npz', allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in 'OCHLV']
days = np.array([str(x) for x in d['days']]); syms = [str(s)[-6:] for s in d['syms']]
T, N = C.shape
main = np.array([s[:3] in ('600','601','603','605','000','001','002','003') for s in syms])
pc = np.vstack([np.full((1, N), np.nan), C[:-1]])
with np.errstate(all='ignore'):
    r = C / pc - 1
    valid = main[None, :] & np.isfinite(r) & (V > 0)
    lu = valid & (r >= 0.095)
    dn = valid & (r <= -0.095)
    big = np.abs(r) > 0.25
big = np.where(np.isfinite(r), big, False)
# 连板高度
cb = np.zeros((T, N), int)
for t in range(1, T):
    cb[t] = np.where(lu[t], cb[t-1] + 1, 0)
# 异常窗口：t-5..t+5 任一日 |r|>25%
bigcs = np.vstack([np.zeros((1, N)), np.cumsum(big, 0)])
def badwin(t, h):
    a, b = max(0, t-5), min(T, t+h+1)
    return (bigcs[b] - bigcs[a]) > 0
# ---------- 市场情绪指标（t 日收盘可得）----------
nLU = lu.sum(1); nDN = dn.sum(1); maxH = cb.max(1)
yLU = np.full(T, np.nan); promo = np.full(T, np.nan); promo23 = np.full(T, np.nan); p12 = np.full(T, np.nan)
for t in range(1, T):
    m = lu[t-1] & valid[t]
    if m.sum(): yLU[t] = np.nanmean(r[t, m]); promo[t] = lu[t, m].mean()
    m1 = (cb[t-1] == 1) & valid[t]
    if m1.sum(): p12[t] = lu[t, m1].mean()
    m2 = (cb[t-1] == 2) & valid[t]
    if m2.sum(): promo23[t] = lu[t, m2].mean()
# 涨停家数滚动分位（前120日，不含当日）
nLUpct = np.full(T, np.nan)
for t in range(120, T):
    w = nLU[t-120:t]; nLUpct[t] = (w < nLU[t]).mean()
# ---------- 前瞻收益 ----------
def fwd(entry, h):
    """返回 (R[T,N], ok[T,N])：t 日信号的收益"""
    R = np.full((T, N), np.nan); ok = np.zeros((T, N), bool)
    for t in range(T - h - 1):
        if entry == 'open':
            px = O[t+1]; out = C[t+h]
            with np.errstate(all='ignore'):
                can = valid[t] & (V[t+1] > 0) & np.isfinite(px) & (px > 0) & (px < C[t]*1.095) & (C[t] >= 3)
        else:
            px = C[t]; out = C[t+h-1] if False else C[t+h]
            with np.errstate(all='ignore'):
                can = valid[t] & (r[t] < 0.095) & (C[t] >= 3)
        with np.errstate(all='ignore'):
            rr = out / px - 1
        can &= np.isfinite(rr) & ~badwin(t, h+1)
        R[t] = np.where(can, rr, np.nan); ok[t] = can
    return R, ok
FW = {}
for e in ('open', 'close'):
    for h in (3, 5):
        R, ok = fwd(e, h)
        mk = np.nanmean(np.where(ok, R, np.nan), 1)
        FW[(e, h)] = (R, ok, mk)
start = int(np.searchsorted(days, '2021-01-04'))
COST = 0.0025
def stats(sig, e, h):
    R, ok, mk = FW[(e, h)]
    S = sig & ok
    S[:start] = False
    tt, ii = np.nonzero(S)
    if len(tt) == 0: return None
    x = R[tt, ii]; ex = x - mk[tt]; net = x - COST
    yrs = np.array([days[t][:4] for t in tt])
    # 按日去重：同日多票等权
    dd = defaultdict(list)
    for t, v, xv in zip(tt, net, ex): dd[t].append((v, xv))
    dn_ = np.array([np.mean([a for a, _ in v]) for v in dd.values()])
    dex = np.array([np.mean([b for _, b in v]) for v in dd.values()])
    out = dict(n=int(len(x)), ndays=len(dd), mean=x.mean(), med=float(np.median(x)), win=float((x > 0).mean()),
               net=net.mean(), mkt=float(mk[tt].mean()), ex=ex.mean(), exmed=float(np.median(ex)),
               day_net=dn_.mean(), day_ex=dex.mean())
    for lab, msk in (('21-23', yrs <= '2023'), ('24-26', yrs >= '2024')):
        out[lab] = (int(msk.sum()), float(net[msk].mean()) if msk.sum() else np.nan, float(ex[msk].mean()) if msk.sum() else np.nan)
    out['years'] = {y: (int((yrs == y).sum()), round(float(net[yrs == y].mean())*100, 2), round(float(ex[yrs == y].mean())*100, 2)) for y in sorted(set(yrs))}
    return out
def fmt(name, s):
    if s is None: return f'{name}: 无样本'
    yp = sum(1 for v in s['years'].values() if v[2] > 0)
    return (f"{name}: n={s['n']}({s['ndays']}日) 均{s['mean']:+.2%} 中位{s['med']:+.2%} 胜{s['win']:.0%} 扣费{s['net']:+.2%} "
            f"| 同期主板{s['mkt']:+.2%} 超额{s['ex']:+.2%}(中位{s['exmed']:+.2%}) | 按日去重扣费{s['day_net']:+.2%} 超额{s['day_ex']:+.2%} "
            f"| 21-23 n{s['21-23'][0]} 扣费{s['21-23'][1]:+.2%} 超{s['21-23'][2]:+.2%}; 24-26 n{s['24-26'][0]} 扣费{s['24-26'][1]:+.2%} 超{s['24-26'][2]:+.2%} "
            f"| 超额为正年 {yp}/{len(s['years'])} {s['years']}")
RES = {}
def run(name, sig, entries=(('open', 5), ('open', 3), ('close', 5), ('close', 3))):
    for e, h in entries:
        s = stats(sig.copy(), e, h); key = f'{name} [{e}买 持{h}日]'
        RES[key] = s; print(fmt(key, s)); sys.stdout.flush()
B = lambda v: np.broadcast_to(v[:, None], (T, N))
# ---------- 描述：晋级率 ----------
print('== 晋级率（昨日高度k → 今日涨停）2021-01起 ==')
desc = {}
for k in range(1, 8):
    a = []; per = defaultdict(list)
    for t in range(start, T):
        m = (cb[t-1] == k) & valid[t] if k < 7 else (cb[t-1] >= 7) & valid[t]
        a += list(lu[t, m]); per[days[t][:4]] += list(lu[t, m])
    desc[k] = (len(a), float(np.mean(a)), {y: round(float(np.mean(v)), 3) for y, v in per.items() if v})
    print(f'{k}{"+" if k==7 else ""}板→晋级: n={len(a)} 率{np.mean(a):.1%}', desc[k][2])
print('情绪指标均值: 涨停家数', np.mean(nLU[start:]).round(1), '跌停', np.mean(nDN[start:]).round(1),
      '昨涨停今均', np.nanmean(yLU[start:]).round(4), '最高板中位', np.median(maxH[start:]))
# ---------- 1 首板 / 二板 / 全部涨停（无条件）----------
first = lu & (cb == 1)
second = lu & (cb == 2)
run('S1 首板(全部)', first)
run('S2 二板(全部)', second, (('open', 5), ('open', 3)))
# ---------- 2 冰点→转暖 ----------
iceA = (yLU < 0)                     # 昨日涨停今日均值为负
iceB = (nLUpct <= 0.2)               # 涨停家数处前120日低20%分位
iceC = (maxH <= 3)                   # 连板高度压到≤3
ice = iceA & (iceB | iceC)
warm = np.zeros(T, bool)
for t in range(2, T):
    warm[t] = ice[t-1] & (yLU[t] > 0) & (nLU[t] > nLU[t-1])
print('冰点日数', ice[start:].sum(), '转暖日数', warm[start:].sum(), '/', T-start)
run('S3a 冰点转暖日 首板', first & B(warm), (('open', 5), ('open', 3)))
run('S3b 冰点转暖日 二板', second & B(warm), (('open', 5), ('open', 3)))
run('S3c 冰点日当天 首板(冰点试错)', first & B(ice), (('open', 5), ('open', 3)))
run('S3d 非冰点非转暖日 首板', first & B(~ice & ~warm), (('open', 5), ('open', 3)))
run('S3e 冰点转暖日 全主板(指数择时)', valid & B(warm), (('open', 5), ('close', 5)))
run('S3f 冰点日 全主板', valid & B(ice), (('open', 5), ('close', 5)))
# ---------- 3 昨日涨停溢价分层 ----------
for lo, hi, lab in ((-1, -0.01, '<-1%'), (-0.01, 0.01, '-1~1%'), (0.01, 0.03, '1~3%'), (0.03, 1, '>3%')):
    g = (yLU >= lo) & (yLU < hi)
    run(f'S4 昨涨停今均{lab} 当日首板', first & B(g), (('open', 5),))
    run(f'S4 昨涨停今均{lab} 全主板', valid & B(g), (('open', 5),))
# ---------- 4 龙头首阴 ----------
for K in (4, 5):
    sigA = np.zeros((T, N), bool); sigB = np.zeros((T, N), bool)
    for t in range(1, T):
        lead = (cb[t-1] >= K) & (cb[t-1] == maxH[t-1]) & valid[t]
        sigA[t] = lead & ~lu[t]               # 断板（当日未封板）
        sigB[t] = lead & (r[t] < 0)           # 断板且收阴（跌）
    run(f'S5a 龙头(≥{K}板最高标)断板日', sigA)
    run(f'S5b 龙头(≥{K}板最高标)首阴(收跌)', sigB)
# ---------- 5 最高空间板（唯一）次日 ----------
for K in (3, 5):
    sig = np.zeros((T, N), bool)
    for t in range(T):
        m = (cb[t] == maxH[t]) & (maxH[t] >= K) & lu[t]
        if m.sum() == 1: sig[t] = m
    run(f'S6 唯一最高标(≥{K}板)次日', sig, (('open', 5), ('open', 3)))
# ---------- 6 二板 + 晋级率环境 ----------
hp = (promo23 >= 0.4)
run('S7a 二板 且当日2进3晋级率≥40%', second & B(hp), (('open', 5), ('open', 3)))
run('S7b 二板 且当日2进3晋级率<40%', second & B(~hp & np.isfinite(promo23)), (('open', 5), ('open', 3)))
# 高度突破（最高板创20日新高）当天的首板/二板
brk = np.zeros(T, bool)
for t in range(21, T): brk[t] = maxH[t] > maxH[t-20:t].max()
run('S8 空间突破日(最高板创20日新高) 二板', second & B(brk), (('open', 5),))
# 保存
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)): return None if not np.isfinite(o) else round(float(o), 5)
    if isinstance(o, np.integer): return int(o)
    return o
json.dump(clean(dict(res=RES, promo=desc)), open('/workspace/work/ashare/r18w_dragon/results.json', 'w'), ensure_ascii=False, indent=1)
np.savez('/workspace/work/ashare/r18w_dragon/sentiment.npz', days=days, nLU=nLU, nDN=nDN, yLU=yLU, promo=promo, p12=p12, promo23=promo23, maxH=maxH, ice=ice, warm=warm)
