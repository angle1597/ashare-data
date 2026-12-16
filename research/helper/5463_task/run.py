#!/usr/bin/env python3
"""5463 恐慌腿下游抵消/放大构成审计(续5458):逐槽路径。
5458结论:3月下游增量占总差-42.3%..-94.3%(与即时差反向,抵消),
4月下游占总差+50.5%..+55.1%(与即时差同向,放大)。本项只审计该下游
增量如何逐笔形成:pair离场后每槽资本差 D_j(互换-冻结)初值=即时差,
其后每笔同序列交易使 D_j *= (1+净收益),增量步=步前D_j*净收益;
终点未平仓盯市为最后一步。两槽步按离场日合并成总路径,看累计下游
增量、毛增量(sum|步|)vs净增量、最大单步、途中极值与符号。
分母双报:下游/总差(5458标题口径)与下游/即时差(对即时差的真实抵消/
放大倍率)。只审计,formal_pass=0,不立过滤、不扫阈值、不改冻结、不选优。
口径同5458冻结:主板含退市、PIT isST、恐慌日(nDN>=50)收盘定score
=r20分位+vr分位、次日收盘买入空槽(3槽名次序配槽)、持10日收盘卖
(跌停顺延),成本@0.5%做路径(锚点另报0.25%/1%)。
未核实:修复真值/毒格与新入股vr真值/真实成交价滑点/跨numpy版本排序/
单空槽情形,明说。"""
import numpy as np
from collections import Counter

WS = '/home/hatch/workspace'
W = f'{WS}/18w-work'
d = np.load(f'{W}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in 'OCHLV']
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
bs = np.load(f'{W}/bs_aligned_v2.npz', allow_pickle=True)
ISST = bs['isST'].astype(bool)
T, N = C.shape
main = np.array([s[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C)
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
r20 = np.full_like(C, np.nan)
r20[20:] = Cf[20:] / Cf[:-20] - 1
s0 = days.index('2021-01-04')
e0 = days.index('2026-11-30')
poison = valid & ~np.isfinite(V)
assert poison[:e0 + 1].sum() == 3098 and poison[:e0 + 1].any(0).sum() == 206
print(f'ENV numpy={np.__version__} 面板{T}x{N} 窗口{days[s0]}..{days[e0]} 毒格3098/206股(断言过)')


def vr_of(mode):
    if mode == 'base':
        src, den = np.where(valid, V, 0.), valid.astype(float)
    elif mode == 'zero':
        src, den = np.where(valid & np.isfinite(V), V, 0.), valid.astype(float)
    else:
        src, den = np.where(valid & np.isfinite(V), V, 0.), (valid & np.isfinite(V)).astype(float)
    cs, cn = np.cumsum(src, 0), np.cumsum(den, 0)
    V5 = np.full_like(C, np.nan)
    V60 = np.full_like(C, np.nan)
    V5[5:] = (cs[5:] - cs[:-5]) / np.maximum(cn[5:] - cn[:-5], 1)
    V60[60:] = (cs[60:] - cs[:-60]) / np.maximum(cn[60:] - cn[:-60], 1)
    with np.errstate(all='ignore'):
        return V5 / V60


VR = {m: vr_of(m) for m in ('base', 'zero', 'mean')}
LD = valid & (R <= -0.095)
nDN = (LD & ~ISST & valid).sum(1)


def qrank(X, mask):
    out = np.full(N, np.nan)
    idx = np.where(mask & np.isfinite(X))[0]
    if len(idx):
        out[idx] = (np.argsort(np.argsort(X[idx])) + 0.5) / len(idx)
    return out


def universe(vr, t):
    return main & valid[t] & ~ISST[t] & (Cf[t] >= 3) & np.isfinite(r20[t]) & np.isfinite(vr[t])


_cache = {}


def score_of(mode, t):
    if (mode, t) not in _cache:
        vr = VR[mode]
        U = universe(vr, t)
        _cache[(mode, t)] = (U, np.where(U, qrank(r20[t], U) + qrank(vr[t], U), np.inf))
    return _cache[(mode, t)]


def run_panic(mode, cost=0.005, K=3, hold=10, swap_by_day=None):
    """冻结引擎。swap_by_day:{恐慌日t:(i,j)}仅该日互换两股名次位。
    返回 eq,trades,entry_info,term_slot,open_end。
    trades:(入场t,离场t,股i,净收益,槽j,入场时槽资本)"""
    pdays = sorted(t for t in range(s0 - 1, e0) if nDN[t] >= 50)
    pset = set(pdays)
    pk = {}
    for t in pdays:
        if t < s0:
            continue
        _, score = score_of(mode, t)
        o = np.argsort(score)  # 默认quicksort=冻结
        lst = [int(i) for i in o if np.isfinite(score[i])]
        if swap_by_day and t in swap_by_day:
            i, j = swap_by_day[t]
            a, b = lst.index(i), lst.index(j)
            lst[a], lst[b] = lst[b], lst[a]
        pk[t] = lst
    cap = np.full(K, 1.0 / K)
    hi = [-1] * K
    ent = [0] * K
    exd = [0] * K
    entp = np.zeros(K)
    entcap = np.zeros(K)
    eq = np.zeros(e0 - s0 + 1)
    trades = []
    entry_info = {}
    for t in range(s0, e0 + 1):
        for j in range(K):
            i = hi[j]
            if i >= 0 and t >= exd[j] and ((valid[t, i] and R[t, i] > -0.095) or t == e0):
                r = (C[t, i] if np.isfinite(C[t, i]) else Cf[t, i]) / entp[j] - 1
                cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, r - cost, j, float(entcap[j])))
                hi[j] = -1
        if (t - 1) in pset:
            free = [j for j in range(K) if hi[j] < 0]
            if free:
                pool = [i for i in pk.get(t - 1, []) if np.isfinite(C[t, i]) and R[t, i] < 0.095]
                entry_info[t] = (list(free), [syms[i] for i in pool[:6]])
                for j, i in zip(free, pool[:len(free)]):
                    hi[j] = int(i)
                    ent[j] = t
                    exd[j] = t + hold
                    entp[j] = C[t, i]
                    entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hi[j] >= 0:
                v[j] = cap[j] * Cf[t, hi[j]] / entp[j]
        eq[t - s0] = v.sum()
        if t == e0:
            term_slot = v.copy()
            open_end = list(hi)
    return eq, trades, entry_info, term_slot, open_end


# ---- 锚点:P2表全链数字(同5458) ----
res = {}
for m in ('base', 'zero', 'mean'):
    terms = {}
    for cost in (0.0025, 0.005, 0.01):
        terms[cost] = run_panic(m, cost=cost)
    res[m] = terms
    eq, tr, ei0, ts, oe = terms[0.005]
    dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    print(f'PANIC {m}: 成交{len(tr)}笔 终值@0.25/0.5/1%={terms[0.0025][0][-1]:.4f}/{eq[-1]:.4f}/{terms[0.01][0][-1]:.4f} '
          f'最大回撤@0.5%={dd:.4f} 终点逐槽值={[round(float(x), 6) for x in ts]} 终点持仓={[syms[i] if i >= 0 else None for i in oe]}')
    assert abs(float(ts.sum()) - float(eq[-1])) < 1e-12
    for lab, a, b in (('2021-23', '2021-01-04', '2023-12-29'), ('2024-26', '2024-01-02', '2026-11-30')):
        ia, ib = days.index(a) - s0, days.index(b) - s0
        base = eq[ia - 1] if ia > 0 else 1.0
        print(f'  SEG {m} {lab}({a}..{b}): 净值{base:.4f}->{eq[ib]:.4f} 段收益{eq[ib] / base - 1:+.4%}')
    yr = []
    prev = 1.0
    for y in range(2021, 2027):
        idx = [t for t in range(s0, e0 + 1) if days[t].startswith(str(y))]
        v = eq[idx[-1] - s0]
        yr.append(f'{y}:{v / prev - 1:+.2%}')
        prev = v
    print(f'  YEAR {m} 逐年(年末净值比): ' + ' '.join(yr))
assert abs(res['base'][0.005][0][-1] - 2.0441) < 5e-5 and len(res['base'][0.005][1]) == 117
assert abs(res['zero'][0.005][0][-1] - 2.0832) < 5e-5 and abs(res['mean'][0.005][0][-1] - 2.1006) < 5e-5
assert len(res['zero'][0.005][1]) == 117 and len(res['mean'][0.005][1]) == 117
print('ANCHOR-OK 5458锚点复现:base2.0441 zero2.0832 mean2.1006(@0.5%) 各117笔')

PAIRS = [('2025-02-28', '2025-03-03', ('sz002718', 'sz002730'), '3月对'),
         ('2025-04-07', '2025-04-08', ('sz002131', 'sz002369'), '4月对')]
EXPECT = {('base', '2025-02-28'): (2883, 46 / 2883, 46 / 2883),
          ('zero', '2025-02-28'): (2906, 47 / 2906, 47 / 2906),
          ('mean', '2025-02-28'): (2906, 47 / 2906, 47 / 2906),
          ('base', '2025-04-07'): (2824, 46 / 2824, 45 / 2824),
          ('zero', '2025-04-07'): (2844, 47 / 2844, 47 / 2844),
          ('mean', '2025-04-07'): (2844, 47 / 2844, 48 / 2844)}
# 5458已知@0.5%:总差 / 即时差合计 / 下游增量合计(6位小数)
KNOWN = {('3月对', 'base'): (-0.023682, -0.033694, +0.010012),
         ('3月对', 'zero'): (+0.017337, +0.033694, -0.016357),
         ('3月对', 'mean'): (-0.017337, -0.033694, +0.016357),
         ('4月对', 'base'): (+0.052949, +0.024284, +0.028665),
         ('4月对', 'zero'): (-0.058781, -0.029119, -0.029662),
         ('4月对', 'mean'): (-0.052436, -0.023557, -0.028880)}
for pday, eday, pair, lab in PAIRS:
    t = days.index(pday)
    ia, ib = (syms.index(s) for s in pair)
    for mode in ('base', 'zero', 'mean'):
        U, score = score_of(mode, t)
        eu, ea, eb = EXPECT[(mode, pday)]
        assert int(U.sum()) == eu and abs(score[ia] - ea) < 1e-15 and abs(score[ib] - eb) < 1e-15, (mode, pday)
print('ASSERT-OK 同分score复现:3月三口径全同分,4月zero同分、base/mean差1秩')

# ---- 逐槽下游路径 ----
print('\nPATH 逐对逐口径:pair离场后两槽资本差D_j逐步演化(步增量=步前D_j*该笔净;终点盯市为末步)')
summary = []
for pday, eday, pair, lab in PAIRS:
    t = days.index(pday)
    et = days.index(eday)
    ia, ib = (syms.index(s) for s in pair)
    for mode in ('base', 'zero', 'mean'):
        eq0, tr0, ei0, ts0, oe0 = res[mode][0.005]
        eqf, trf, eif, tsf, oef = run_panic(mode, swap_by_day={t: (ia, ib)})
        total = float(eqf[-1] - eq0[-1])
        k_tot, k_imm, k_down = KNOWN[(lab, mode)]
        assert abs(round(total, 6) - k_tot) < 5e-7, (lab, mode, total)
        assert Counter((k[0], k[1], k[2]) for k in tr0) == Counter((k[0], k[1], k[2]) for k in trf)
        assert len(trf) == 117
        kp = {}
        for s, i in zip(pair, (ia, ib)):
            ks = [k for k in tr0 if k[2] == i and k[0] == et]
            assert len(ks) == 1, (lab, mode, s)
            kp[s] = ks[0]
        ka, kb = kp[pair[0]], kp[pair[1]]
        assert ka[1] == kb[1]
        ja, jb = ka[4], kb[4]
        assert ja != jb
        a, b = ka[5], kb[5]
        ra, rb = ka[3], kb[3]
        # 其后逐槽序列全同(下游不换交易)
        for j in range(3):
            seq0 = [(k[0], k[1], k[2], k[3]) for k in tr0 if k[4] == j and k[0] > et]
            seqf = [(k[0], k[1], k[2], k[3]) for k in trf if k[4] == j and k[0] > et]
            assert seq0 == seqf, (lab, mode, j)
        third = [j for j in range(3) if j not in (ja, jb)][0]
        assert abs(float(tsf[third] - ts0[third])) < 1e-12
        # 每槽:即时差/G/下游增量 + 逐步
        slot = {}
        steps = []  # (离场t, 槽j, 股, 净, 步前D, 步增量, 是否盯市步)
        for j, imm, cap_exit0 in ((ja, a * (rb - ra), a * (1 + ra)),
                                  (jb, b * (ra - rb), b * (1 + rb))):
            G = float(ts0[j] / cap_exit0)
            later = [k for k in tr0 if k[4] == j and k[0] > et]
            prod = float(np.prod([1 + k[3] for k in later])) if later else 1.0
            mark = G / prod
            term_diff = float(tsf[j] - ts0[j])
            assert abs(imm * G - term_diff) < 1e-9, (lab, mode, j)
            D = imm
            for k in later:
                steps.append((k[1], j, syms[k[2]], k[3], D, D * k[3], False, days[k[0]]))
                D *= (1 + k[3])
            steps.append((e0, j, syms[oe0[j]] if oe0[j] >= 0 else '-', mark - 1, D, D * (mark - 1), True, '终点盯市'))
            D *= mark
            assert abs(D - term_diff) < 1e-9, (lab, mode, j, D, term_diff)
            slot[j] = dict(imm=imm, G=G, prod=prod, mark=mark, term_diff=term_diff,
                           down=term_diff - imm, n_later=len(later))
        imm_total = slot[ja]['imm'] + slot[jb]['imm']
        down_total = total - imm_total
        assert abs(round(imm_total, 6) - k_imm) < 5e-7, (lab, mode, imm_total)
        assert abs(round(down_total, 6) - k_down) < 5e-7, (lab, mode, down_total)
        steps.sort(key=lambda x: (x[0], x[1]))
        assert abs(sum(s[5] for s in steps) - down_total) < 1e-9
        tied = score_of(mode, t)[1][ia] == score_of(mode, t)[1][ib]
        print(f'\n{lab} {mode} {"同分翻转" if tied else "非同分强制互换(非排序可达)"} 恐慌日{pday} 入场{eday} pair离场{days[ka[1]]}')
        print(f'  PAIR 冻结:{pair[0]}槽{ja}资本{a:.6f}净{ra:+.4%} | {pair[1]}槽{jb}资本{b:.6f}净{rb:+.4%}')
        for j in (ja, jb):
            s = slot[j]
            print(f'  SLOT{j}: 即时差{s["imm"]:+.6f} G={s["G"]:.6f}(其后{s["n_later"]}笔连乘{s["prod"]:.6f}'
                  f'x终点盯市{s["mark"]:.6f}) 下游增量{s["down"]:+.6f}(=即时差*(G-1)) 终值差{s["term_diff"]:+.6f}')
        print(f'  TOTAL 即时{imm_total:+.6f} + 下游{down_total:+.6f} = 总差{total:+.6f}; '
              f'下游/总差{down_total / total:+.1%}(5458口径) 下游/即时{down_total / imm_total:+.1%}'
              f'({"抵消即时差" if down_total * imm_total < 0 else "放大即时差"}); 总差/即时{total / imm_total:.4f}x')
        # 合并路径
        cum_down = 0.0
        path = []
        for (xt, j, sym, net, d_before, delta, is_mark, ent_lab) in steps:
            cum_down += delta
            path.append((xt, j, sym, net, delta, cum_down, is_mark, ent_lab))
        for n, (xt, j, sym, net, delta, cum, is_mark, ent_lab) in enumerate(path, 1):
            print(f'  STEP{n:02d} {days[xt]} 槽{j} {sym} {"盯市" if is_mark else "离场"}净{net:+.4%} '
                  f'步增量{delta:+.6f} 累计下游{cum:+.6f} 累计/即时{cum / imm_total:+.1%} '
                  f'总差当前{imm_total + cum:+.6f}')
        gross = sum(abs(s[5]) for s in steps)
        top = sorted(steps, key=lambda s: -abs(s[5]))[:3]
        n_pos = sum(1 for s in steps if s[5] > 0)
        n_neg = sum(1 for s in steps if s[5] < 0)
        cum_series = [p[5] for p in path]
        ext = max(cum_series, key=abs)
        ext_i = int(np.argmax([abs(x) for x in cum_series]))
        sign_flips = sum(1 for x, y in zip([imm_total] + [imm_total + c for c in cum_series],
                                           [imm_total + c for c in cum_series]) if x * y < 0)
        print(f'  GROSS 步数{len(steps)}(正步{n_pos}/负步{n_neg}) 毛增量sum|步|={gross:.6f} '
              f'净下游{down_total:+.6f} 净/毛{abs(down_total) / gross:.1%} '
              f'累计下游途中极值{ext:+.6f}@STEP{ext_i + 1}({days[path[ext_i][0]]}) '
              f'总差途中变号{sign_flips}次')
        for s in top:
            print(f'  TOPSTEP {days[s[0]]} 槽{s[1]} {s[2]} {"盯市" if s[6] else "离场"}净{s[3]:+.4%} '
                  f'步增量{s[5]:+.6f} 占毛{gross and abs(s[5]) / gross:.1%} 占净下游{s[5] / down_total:+.1%}')
        # 分槽毛/净
        for j in (ja, jb):
            sj = [s for s in steps if s[1] == j]
            gj = sum(abs(s[5]) for s in sj)
            print(f'  SLOTGROSS 槽{j}: 步数{len(sj)} 毛{gj:.6f} 净{slot[j]["down"]:+.6f} '
                  f'净/毛{abs(slot[j]["down"]) / gj:.1%} 盯市步增量{sj[-1][5]:+.6f}')
        summary.append((lab, mode, tied, imm_total, down_total, total, gross, top[0],
                        ext, days[path[ext_i][0]], sign_flips, slot, ja, jb))

print('\nSUMMARY 下游抵消/放大构成(双分母:下游/总差=5458标题口径;下游/即时=对即时差真实倍率)')
for lab, mode, tied, imm, down, total, gross, top1, ext, ext_day, flips, slot, ja, jb in summary:
    print(f' {lab} {mode} {"同分" if tied else "强制"}: 即时{imm:+.6f} 下游{down:+.6f} 总{total:+.6f} '
          f'下游/总{down / total:+.1%} 下游/即时{down / imm:+.1%} 总/即时{total / imm:.4f}x '
          f'槽{ja}下游{slot[ja]["down"]:+.6f}(G={slot[ja]["G"]:.4f}) 槽{jb}下游{slot[jb]["down"]:+.6f}(G={slot[jb]["G"]:.4f}) '
          f'毛{gross:.6f} 净/毛{abs(down) / gross:.1%} 最大单步{top1[5]:+.6f}@{days[top1[0]]}槽{top1[1]}{top1[2]} '
          f'途中极值{ext:+.6f}@{ext_day} 变号{flips}次')
print('\nNOTE 下游步增量符号=步前槽资本差符号x该笔净符号;两槽即时差恒反号,故同一方向行情对两槽'
      '增量反号,净下游是两槽逐步增量的净额。路径只由其后同序列交易净收益与终点盯市决定,不换交易。')
print('UNVERIFIED 修复真值(zero/mean孰真)/毒格与新入股vr真值/真实成交价与滑点/跨numpy版本同分顺序/'
      '只剩1空槽时翻转决定入选的情形(本样本未发生)/下游19项精确修正数/周等权t与差值t:未核实;'
      '路径在0.25%/1%成本下未算(本项仅@0.5%);4月base/mean为强制互换量级、非排序可达;'
      '终点盯市步为未平仓盯市、非已实现离场')
print('formal_pass=0')
print('DONE 5463')
