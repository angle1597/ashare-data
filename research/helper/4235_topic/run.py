#!/usr/bin/env python3
"""4235 各主线策略相关性矩阵: 周收益相关系数, 判断组合分散效果 (formal_pass=0, 描述性审计)。
五条日收益序列统一窗口 2021-01-04..2026-11-30 (1431交易日), 同面板 cache_full5_v2+bs_aligned_v2,
再按 ISO 年-周聚合周收益 prod(1+r_d)-1, 算 Pearson 相关矩阵 (共同周) + 样本周数。
序列口径 (复用 4222-4230, 差异如实标注, 不强行统一):
 62冷门爆发日变体 = 4222 冻结引擎 (PIT isST, T+1收盘买, 8槽持10日, 爆发日候选>20不进槽, 扣0.5%往返);
   日序列取 30 种子 (0-29) 每日 NAV 的跨种子中位再差分 (终值中位须复现 2.7307, assert 不过停)。
 W4 = 4223 全窗定义 (首板涨停>=9.8%近似, rp60<=0.5, PIT非ST, 价>=3, t+1开盘gap[-4%,-3%]买 t+2收盘卖,
   net=gross-0.5%); 无组合引擎: 周收益主口径 = 该周内离场交易 prod(1+net)-1, 无离场周记 0 (现金闲置),
   逐笔全仓口径忽略同周重叠资金占用 (同 4223 term_seq); 敏感性另报仅 W4 活跃周 (有离场) 的两两相关。
 等权PIT = 4223 PIT (资格取 t-1: 有成交&非ST&Cf>=3, 每日等权再平衡, 毛收益未扣成本)。
 小市值Q1 = 4229 (月末按 PIT 真实市值 totalShare(pubDate<=形成日)x未复权收盘 分五组取最小20%,
   次月持有组内每日等权, 毛收益未扣成本)。
 低价3-5 = 4230 (资格取 t-1 非ST有成交, Cf[t-1] in [3,5], 每日等权, 毛收益未扣成本)。
口径差异 (未核实): 62/W4 为扣 0.5% 往返的净收益, 三个篮子为毛收益 (月度换手成本未摊入周收益,
 摊入方式会改变周相关的小数位, 未核实); 62 为 8 槽组合 NAV, W4 为逐笔全仓+现金周, 篮子为数百至
 数千只每日再平衡组合, 波动量级不可直接比, 相关系数只读共动方向/强度。
组合分散读数 (预固定等权, 不扫权重): 全5 / 篮子3(等权+Q1+低价) / 主动2(62+W4) 周再平衡等权组合的
 周波动 vs 成分平均周波动 (分散比), 周频终值与最大回撤 (周频, 与日频终值口径不同)。
试验计数=1 (相关矩阵描述, 不设门, 不跑五线与奇偶分半, 不产生新候选)。"""
import warnings, hashlib, datetime
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
W = '/home/hatch/workspace/18w-work'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:16]
print('SHA cache_full5_v2', sha(f'{W}/data/cache_full5_v2.npz'),
      'bs_aligned_v2', sha(f'{W}/bs_aligned_v2.npz'), 'fin_bs', sha(f'{W}/data/fin_bs.csv.gz'))
d = np.load(f'{W}/data/cache_full5_v2.npz'); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]; T, N = C.shape
b = np.load(f'{W}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool); close_bs = b['close_bs'].astype(float)
assert list(b['days']) == days and list(b['syms']) == syms
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
Rc = np.where(np.abs(R) > 0.25, 0.0, R); valid = np.isfinite(C) & (np.abs(R) <= 0.25)
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
idx = [t for t, x in enumerate(days) if '2021-01-04' <= x <= '2026-11-30']
s, e = idx[0], idx[-1]
print(f'WINDOW days={len(idx)} {days[s]}..{days[e]}')
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])

def ew_rets(mask_fn):
    """4223/4229/4230 每日等权再平衡毛收益序列 (窗口内)。"""
    rets, ns = [], []
    for t in idx:
        m = valid[t] & mask_fn(t); ns.append(int(m.sum()))
        rets.append(float(np.mean(Rc[t, m])))
    return np.array(rets), float(np.mean(ns))

# ---------- 等权 PIT (4223) ----------
ew_r, ew_n = ew_rets(lambda t: np.isfinite(C[t-1]) & (V[t-1] > 0) & (~isST[t-1]) & (Cf[t-1] >= 3))
# ---------- 低价 3-5 (4230) ----------
elig_prev = np.zeros((T, N), bool); elig_prev[1:] = traded[:-1] & (~isST[:-1])
price_prev = np.full((T, N), np.nan); price_prev[1:] = Cf[:-1]
LOW = elig_prev & (price_prev >= 3) & (price_prev <= 5)
low_r, low_n = ew_rets(lambda t: LOW[t])
# ---------- 小市值 Q1 (4229) ----------
fin = pd.read_csv(f'{W}/data/fin_bs.csv.gz', usecols=['code','pubDate','totalShare'], dtype={'code': str})
fin['code'] = fin['code'].str.replace('.', '', regex=False)
fin = fin[fin['totalShare'] > 0].sort_values(['code','pubDate'])
sidx = {x: i for i, x in enumerate(syms)}
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
share = np.full((T, N), np.nan)
for code, g in fin.groupby('code'):
    j = sidx.get(code)
    if j is None: continue
    pub = np.array([pd.Timestamp(x).toordinal() for x in g['pubDate']])
    val = g['totalShare'].values.astype(float)
    k = np.searchsorted(pub, day_ord, side='right') - 1
    ok = k >= 0; share[ok, j] = val[k[ok]]
mcap = close_bs * share
months = sorted({days[t][:7] for t in idx})
Q1 = np.zeros((T, N), bool); form_n = []
for mo in months:
    ft = [t for t in range(T) if days[t][:7] < mo][-1]
    elig = main & np.isfinite(C[ft]) & (V[ft] > 0) & (~isST[ft]) & (Cf[ft] >= 3) \
        & np.isfinite(mcap[ft]) & (mcap[ft] > 0)
    ii = np.where(elig)[0]; order = ii[np.argsort(mcap[ft, ii])]
    q1 = order[:int(0.2*len(order))]; form_n.append(len(q1))
    hold = [t for t in idx if days[t][:7] == mo]
    Q1[np.ix_(hold, q1)] = True
q1_r, q1_n = ew_rets(lambda t: Q1[t])
print(f'FORM Q1 formations={len(months)} q1_n_mean={np.mean(form_n):.1f}')

# ---------- 62 冷门爆发日变体 (4222 冻结引擎, 扩日 NAV) ----------
ISST = isST.astype(float)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full((T, N), np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full((T, N), np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full((T, N), np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask62 = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
strat_cands = {}
for t in range(s, e):
    if int(mask62[t-1].sum()) > 20: continue          # 爆发日信号不进槽
    ii = np.where(mask62[t-1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii): strat_cands[t] = ii
def run62(seed):
    rng = np.random.default_rng(seed); K, Hd, cost = 8, 10, 0.005
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); ntr = 0
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (P[t, i]/P[ent[j], i] - cost); hold[j] = -1; ntr += 1
        if t < e and t in strat_cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = {h for h in hold if h >= 0}
                cl = [i for i in strat_cands[t] if i not in held]
                if cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, ntr
eqs, ntrs = [], []
for sd in range(30):
    eq, ntr = run62(sd); eqs.append(eq); ntrs.append(ntr)
eqs = np.array(eqs)
med_term = float(np.median(eqs[:, -1]))
print(f'COLD62 seeds=30 terminal_median={med_term:.4f} target4222=2.7307 diff={med_term-2.7307:+.4f} '
      f'trades_median={np.median(ntrs):.0f} entry_days={len(strat_cands)}')
assert abs(med_term - 2.7307) < 0.0001, '62 replica failed, stop'
nav62 = np.median(eqs, axis=0)                        # 每日跨种子中位 NAV
r62 = np.empty(len(idx)); r62[0] = nav62[0]-1.0; r62[1:] = nav62[1:]/nav62[:-1]-1

# ---------- W4 (4223 全窗逐笔) ----------
ret = np.full((T, N), np.nan); ret[1:] = C[1:]/C[:-1]-1
limit = np.isfinite(ret) & (ret >= 0.098)
lo60 = np.full((T, N), np.nan); hi60b = np.full((T, N), np.nan)
lo60[59:] = np.nanmin(sw(C, 60, axis=0), axis=2); hi60b[59:] = np.nanmax(sw(C, 60, axis=0), axis=2)
rp60 = (C-lo60)/np.where(hi60b-lo60 == 0, np.nan, hi60b-lo60)
trades = []                                           # (exit_t, entry_day, net)
for ti in range(2, T-2):
    if not ('2021-01-01' <= days[ti+1] <= '2026-11-30'): continue
    ok = limit[ti] & ~limit[ti-1] & ~limit[ti-2] & (~isST[ti]) & (C[ti] >= 3) \
        & np.isfinite(rp60[ti]) & (rp60[ti] <= 0.5)
    gap = O[ti+1]/C[ti]-1
    band = ok & np.isfinite(gap) & (gap >= -0.04) & (gap <= -0.03)
    for j in np.where(band)[0]:
        if all(np.isfinite(x) and x > 0 for x in (O[ti+1, j], C[ti+1, j], C[ti+2, j])):
            trades.append((ti+2, days[ti+1], float(C[ti+2, j]/O[ti+1, j]-1-0.005)))
trades.sort()
g = np.array([x[2] for x in trades])
print(f'W4 trades={len(trades)} entry={trades[0][1]}..{trades[-1][1]} term_seq={np.prod(1+g):.4f} '
      f'target4223=5.3510 diff={np.prod(1+g)-5.3510:+.4f} net_mean%={g.mean()*100:+.4f}')
# W4 日序列: 离场日 prod(1+net)-1, 无离场日 0 (逐笔全仓+现金, 同周/同日重叠未扣资金占用)
w4_r = np.zeros(len(idx)); pos = {t: i for i, t in enumerate(idx)}
exit_by_day = {}
for xt, _, net in trades:
    if xt in pos: exit_by_day.setdefault(xt, []).append(net)
for xt, nets in exit_by_day.items():
    w4_r[pos[xt]] = float(np.prod(1+np.array(nets))-1)
print(f'W4 exits_in_window={sum(len(v) for v in exit_by_day.values())}/{len(trades)} '
      f'exit_days={len(exit_by_day)} (离场超出窗口的交易不入日序列, 计数见此行)')

# ---------- 锚点对账 (日频终值) ----------
for nm, r, dn, tgt in [('COLD62_medNAV', r62, np.nan, 2.7307), ('W4_cashseq', w4_r, np.nan, 5.3510),
                       ('EW_PIT', ew_r, ew_n, 1.3400), ('Q1_small', q1_r, q1_n, 2.6658),
                       ('LOW_3to5', low_r, low_n, 1.9367)]:
    term = float(np.prod(1+r))
    print(f'ANCHOR {nm} daily_n={dn:.1f} term_daily={term:.4f} target={tgt:.4f} diff={term-tgt:+.4f} '
          f'daily_mean%={r.mean()*100:+.4f} daily_sd%={r.std(ddof=1)*100:.4f} zero_days={int((r==0).sum())}/{len(r)}')

# ---------- ISO 周聚合 ----------
wk_key = []
for t in idx:
    iso = datetime.date.fromisoformat(days[t]).isocalendar()
    wk_key.append((iso[0], iso[1]))
weeks = sorted(set(wk_key))
wpos = {w: i for i, w in enumerate(weeks)}
wdays = np.zeros(len(weeks), int)
for k in wk_key: wdays[wpos[k]] += 1
def weekly(r):
    out = np.ones(len(weeks))
    for i, k in enumerate(wk_key): out[wpos[k]] *= (1+r[i])
    return out-1
names = ['COLD62', 'W4', 'EW_PIT', 'Q1_small', 'LOW_3to5']
daily = [r62, w4_r, ew_r, q1_r, low_r]
WR = np.column_stack([weekly(r) for r in daily])
print(f'WEEKS n_weeks={len(weeks)} first={weeks[0]} last={weeks[-1]} '
      f'days_per_week min={wdays.min()} median={np.median(wdays):.0f} max={wdays.max()} '
      f'weeks_lt3days={int((wdays<3).sum())} weeks_ge4days={int((wdays>=4).sum())}')
for i, nm in enumerate(names):
    w = WR[:, i]
    print(f'WEEKLY {nm} n={len(w)} mean%={w.mean()*100:+.4f} sd%={w.std(ddof=1)*100:.4f} '
          f'win%={(w>0).mean()*100:.2f} zero_weeks={int((w==0).sum())} '
          f'min%={w.min()*100:+.4f} max%={w.max()*100:+.4f} term={np.prod(1+w):.4f}')

def corr_mat(X):
    return np.corrcoef(X, rowvar=False)
def print_corr(label, X, ns):
    Cm = corr_mat(X)
    print(f'CORR {label} n_weeks={ns}')
    print('CORR_HDR ' + ' '.join(names))
    for i, nm in enumerate(names):
        print(f'CORR_ROW {label} {nm} ' + ' '.join(f'{Cm[i,j]:+.4f}' for j in range(len(names))))
    off = [Cm[i, j] for i in range(len(names)) for j in range(i+1, len(names))]
    print(f'CORR_SUM {label} offdiag_mean={np.mean(off):+.4f} offdiag_min={np.min(off):+.4f} '
          f'offdiag_max={np.max(off):+.4f} pairs=' +
          ' '.join(f'{names[i]}-{names[j]}={Cm[i,j]:+.4f}'
                   for i in range(len(names)) for j in range(i+1, len(names))))
    return Cm
Cm = print_corr('ALLWEEKS', WR, len(weeks))
# 敏感性1: 仅 >=3 交易日的周
sel3 = wdays >= 3
print_corr('GE3DAYS', WR[sel3], int(sel3.sum()))
# 敏感性2: W4 活跃周 (该周有离场, w4 周收益 != 0 的周为代理; 恰为0的活跃周极罕见, 见计数)
active = WR[:, 1] != 0
exit_weeks = {wk_key[pos[xt]] for xt in exit_by_day}
print(f'W4_ACTIVE weeks_with_exit={len(exit_weeks)} weeks_w4ret_nonzero={int(active.sum())} '
      f'zero_week_share={(~active).mean():.4f}')
print_corr('W4ACTIVE', WR[active], int(active.sum()))
# 分段: 2021-23 vs 2024-26 (按周所属 ISO 年)
yr = np.array([w[0] for w in weeks])
print_corr('Y2021_2023', WR[yr <= 2023], int((yr <= 2023).sum()))
print_corr('Y2024_2026', WR[yr >= 2024], int((yr >= 2024).sum()))
# Spearman (秩相关, 稳健性附带)
from scipy.stats import rankdata
print_corr('SPEARMAN_ALL', np.column_stack([rankdata(WR[:, i]) for i in range(len(names))]), len(weeks))

# ---------- 预固定等权组合分散读数 (周再平衡) ----------
def combo(label, cols):
    X = WR[:, cols]; r = X.mean(axis=1)
    nav = np.cumprod(1+r)
    dd = float((np.concatenate([[1], nav])/np.maximum.accumulate(np.concatenate([[1], nav]))-1).min())
    print(f'COMBO {label} members={"+".join(names[c] for c in cols)} weekly_mean%={r.mean()*100:+.4f} '
          f'weekly_sd%={r.std(ddof=1)*100:.4f} avg_member_sd%={np.mean(X.std(ddof=1,axis=0))*100:.4f} '
          f'divers_ratio_sd={r.std(ddof=1)/np.mean(X.std(ddof=1,axis=0)):.4f} '
          f'term_weekly={nav[-1]:.4f} maxDD_weekly={dd:.4f} '
          f'mean_over_sd_x_sqrt52={r.mean()/r.std(ddof=1)*np.sqrt(52):+.4f}')
combo('ALL5', [0, 1, 2, 3, 4])
combo('BASKETS3', [2, 3, 4])
combo('ACTIVE2', [0, 1])
combo('COLD62_EW', [0, 2])
combo('COLD62_Q1', [0, 3])
for i, nm in enumerate(names):
    r = WR[:, i]; nav = np.cumprod(1+r)
    dd = float((np.concatenate([[1], nav])/np.maximum.accumulate(np.concatenate([[1], nav]))-1).min())
    print(f'SINGLE {nm} weekly_sd%={r.std(ddof=1)*100:.4f} term_weekly={nav[-1]:.4f} maxDD_weekly={dd:.4f} '
          f'mean_over_sd_x_sqrt52={r.mean()/r.std(ddof=1)*np.sqrt(52):+.4f}')
print('NOTE 口径差异未核实: 62/W4扣0.5%往返净收益 vs 三篮子毛收益(月度换手成本未摊入周收益); '
      '62=8槽组合NAV中位(30种子), W4=逐笔全仓+无离场周现金0(重叠资金占用未扣, 非真实组合), '
      '篮子=数百至数千只每日再平衡; W4零周占比高, 全周相关被现金周稀释, 活跃周相关为共动读数, 两者都报不挑')
print('NOTE 未核实: 粗复权Cf前填vs精确复权; 涨停9.8%近似; Q1股本季报陈旧; 低价/小市值与62候选池重叠度未测, '
      '相关高低不作因果读; 周频终值/回撤与日频口径不同(周内路径未计)')
print('formal_pass=0')
