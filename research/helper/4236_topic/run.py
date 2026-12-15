#!/usr/bin/env python3
"""4236 等权组合各主线(W4/冷门池/公告)合成后终值、回撤、两段, 不调权重, 仅1/N (formal_pass=0)。
复用4235周收益序列构造: 统一窗口2021-01-04..2026-11-30(1431交易日), ISO年-周聚合
周收益 prod(1+r_d)-1, 共303周; 组合=成分周收益算术均值(周再平衡1/N), 不扫权重/阈值。
三条主线:
 W4 = 4223/4235定义(首板涨停>=9.8%近似且前2日无涨停, rp60<=0.5, PIT非ST, 价>=3,
   t+1开盘gap[-4%,-3%]买t+2收盘卖, net=gross-0.5%); 周序列=离场周 prod(1+net)-1,
   无离场周记0(现金)。逐笔全仓, 同周重叠资金占用未扣(口径差异未核实, 非真实组合)。
 冷门池62 = 4222/4235冻结引擎(爆发日候选>20不进槽, 8槽持10日, T+1收盘买, 扣0.5%往返);
   日序列=30种子每日NAV跨种子中位差分(终值中位须复现2.7307, assert不过停)。
 公告ANN548 = 548季报epsTTM负转正披露x低位冷票 hold5(预注册冻结规格逐字复用事件构造:
   fin_bs同code按statDate排序epsTTM上期<0本期>0, statDate月∈{3,6,9}, 同code+statDate
   最早pubDate, 180日去重, 买入=pubDate后首个交易日开盘, pos60[买入-1]<=0.40且前20日
   涨幅<=0, 前收>=3/非ST/开盘未封死/1万整手可买, 持5日封跌停顺延<=60日)。
   公告周序列构造(未核实): 主口径=548顺序不重叠篮子(单只1万整手, 同日多事件随机取1,
   持仓期不新开, 种子0-29)逐日NAV的跨种子中位再差分, 持仓日按Cf/O[en]盯市、
   成本0.5%在离场日扣、空仓期现金; 终值中位须复现548篮子中位1.9259(assert)。
   敏感性附带离场周全额复利版 prod(1+f*(r-0.5%))-1+无离场周0(与W4同法):
   同周扎堆事件全额复利会灌爆终值, 只作构造敏感性、不用作组合主口径。
读数: 单线/三线1/3/三对1/2(预固定, 不挑) 的周频终值/最大回撤/两段(ISO年<=2023的152周
 vs >=2024的151周, 段内终值与段内回撤)/周均值/周sd/周t=mean/(sd/sqrt(n))/胜率/零周数;
 附带买入持有1/N(期初等权不调仓, NAV=成分周NAV均值)作再平衡口径对照。
试验计数=1(描述性合成审计, 不设门, 不跑五线与奇偶分半, 不产生新候选)。"""
import warnings, hashlib, datetime, bisect
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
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
b = np.load(f'{W}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 trial_count=1')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
Rc = np.where(np.abs(R) > 0.25, 0.0, R)
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
idx = [t for t, x in enumerate(days) if '2021-01-04' <= x <= '2026-11-30']
s, e = idx[0], idx[-1]
pos = {t: i for i, t in enumerate(idx)}
print(f'WINDOW days={len(idx)} {days[s]}..{days[e]}')
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])

# ---------- 62 冷门爆发日变体 (4222/4235 冻结引擎逐字复用) ----------
ISST = isST.astype(float)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full((T, N), np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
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
    if int(mask62[t-1].sum()) > 20: continue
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
nav62 = np.median(eqs, axis=0)
r62 = np.empty(len(idx)); r62[0] = nav62[0]-1.0; r62[1:] = nav62[1:]/nav62[:-1]-1

# ---------- W4 (4223/4235 全窗逐笔) ----------
ret = np.full((T, N), np.nan); ret[1:] = C[1:]/C[:-1]-1
limit = np.isfinite(ret) & (ret >= 0.098)
lo60 = np.full((T, N), np.nan); hi60b = np.full((T, N), np.nan)
lo60[59:] = np.nanmin(sw(C, 60, axis=0), axis=2); hi60b[59:] = np.nanmax(sw(C, 60, axis=0), axis=2)
rp60 = (C-lo60)/np.where(hi60b-lo60 == 0, np.nan, hi60b-lo60)
trades = []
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
assert len(trades) == 195 and abs(np.prod(1+g)-5.3510) < 0.0001, 'W4 replica failed, stop'
w4_r = np.zeros(len(idx)); exit_by_day = {}
for xt, _, net in trades:
    if xt in pos: exit_by_day.setdefault(xt, []).append(net)
for xt, nets in exit_by_day.items():
    w4_r[pos[xt]] = float(np.prod(1+np.array(nets))-1)
print(f'W4 exits_in_window={sum(len(v) for v in exit_by_day.values())}/{len(trades)} exit_days={len(exit_by_day)}')

# ---------- 公告 ANN548 (548 事件构造逐字复用, hold5) ----------
CAP, COST = 10000.0, 0.005
code_idx = {}
for i, sy in enumerate(syms): code_idx.setdefault(sy[-6:], i)
fin = pd.read_csv(f'{W}/data/fin_bs.csv.gz', dtype={'code': str})
fin = fin.dropna(subset=['epsTTM', 'pubDate', 'statDate'])
fin['statDate'] = pd.to_datetime(fin.statDate); fin['pubDate'] = pd.to_datetime(fin.pubDate)
fin = fin.sort_values(['code', 'statDate', 'pubDate']).drop_duplicates(subset=['code', 'statDate'], keep='first')
fin['eps_prev'] = fin.groupby('code').epsTTM.shift(1)
mm = fin[(fin.statDate.dt.month.isin([3, 6, 9])) & (fin.epsTTM > 0) & (fin.eps_prev < 0)]
mm = mm.sort_values('pubDate').drop_duplicates(subset=['code', 'statDate'], keep='first')
mm = mm.assign(code6=mm.code.str[-6:], pub=mm.pubDate.dt.strftime('%Y-%m-%d'))
allr = mm[['code6', 'pub']].rename(columns={'code6': 'code', 'pub': 'signal_date'}).sort_values(['code', 'signal_date'])
keep, last = [], {}
for c, sd_ in zip(allr.code, allr.signal_date):
    dd = datetime.date.fromisoformat(sd_)
    if c not in last or (dd-last[c]).days > 180:
        keep.append((c, sd_)); last[c] = dd
inc = np.zeros((T, N), bool)
for code, sd_ in keep:
    bi = bisect.bisect_right(days, sd_)
    if bi >= T or code not in code_idx: continue
    inc[bi, code_idx[code]] = True
sig = inc.copy(); n_mapped = int(inc.sum()); sig[:s] = False; sig[e+1:] = False
pos60 = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w_ = sw(C[:, j0:j0+512], 60, axis=0)
    mn = np.nanmin(w_, axis=2); mx = np.nanmax(w_, axis=2)
    pos60[59:, j0:j0+512] = np.where(mx > mn, (C[59:, j0:j0+512]-mn)/np.where(mx > mn, mx-mn, np.nan), np.nan)
lowcold = np.zeros((T, N), bool)
lowcold[61:] = (pos60[60:-1] <= 0.40) & (Cf[60:-1]/Cf[40:-21]-1 <= 0)
n_before = int(sig.sum()); sig = sig & lowcold
print(f'ANN548 funnel raw={len(allr)} dedup180={len(keep)} mapped={n_mapped} '
      f'signal_before_lowcold={n_before} signal={int(sig.sum())} signal_days={int((sig.sum(1)>0).sum())}')
jdx = np.arange(N)
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T-1, dtype=np.int32); _nxt = np.full(N, T-1, dtype=np.int32)
for _t in range(T-1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T-1), jdx], np.minimum(ex+60, T-1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
ev = []; sk = dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
for t in range(s, e+1):
    if not sig[t].any(): continue
    ex_tgt = t+5-1
    if ex_tgt >= T: continue
    ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32))
    for i in np.where(sig[t])[0]:
        o = O[t, i]
        if not np.isfinite(o) or o <= 0: sk['no_open'] += 1; continue
        if isST[t, i]: sk['st_en'] += 1; continue
        if Cf[t-1, i] < 3: sk['lowprice'] += 1; continue
        if o >= 1.095*Cf[t-1, i]: sk['sealed'] += 1; continue
        sh = int(CAP//(o*100))*100
        if sh <= 0: sk['lot0'] += 1; continue
        if not ok[i]: sk['exit_void'] += 1; continue
        ev.append(dict(en=t, ex=int(ex_all[i]), i=int(i), f=float(sh*o/CAP),
                       r=float(C[ex_all[i], i]/o-1), date=days[t]))
nets = np.array([x['r']-COST for x in ev]); facs = np.array([x['f']*(x['r']-COST) for x in ev])
print(f'ANN548 buyable={len(ev)} target548=153 entry_days={len({x["en"] for x in ev})} skips={sk} '
      f'net_mean%={nets.mean()*100:+.4f} net_median%={np.median(nets)*100:+.4f} win%={(nets>0).mean()*100:.2f} '
      f'f_mean={np.mean([x["f"] for x in ev]):.4f} entry={ev[0]["date"]}..{ev[-1]["date"]}')
assert len(ev) == 153, 'ANN548 replica failed, stop'
# 公告日序列(未核实构造): 离场日 prod(1+f*(r-cost))-1, 无离场日0; 全额版附带
ann_r = np.zeros(len(idx)); ann_full_r = np.zeros(len(idx)); ann_exit = {}
for x in ev:
    if x['ex'] in pos: ann_exit.setdefault(x['ex'], []).append(x)
for xt, xs in ann_exit.items():
    ann_r[pos[xt]] = float(np.prod(1+np.array([x['f']*(x['r']-COST) for x in xs]))-1)
    ann_full_r[pos[xt]] = float(np.prod(1+np.array([x['r']-COST for x in xs]))-1)
print(f'ANN548 exits_in_window={sum(len(v) for v in ann_exit.values())}/{len(ev)} exit_days={len(ann_exit)} '
      f'term_cashseq_f_sens={np.prod(1+ann_r):.4f} term_cashseq_fullnet_sens={np.prod(1+ann_full_r):.4f} '
      f'(离场周全额复利敏感性, 同周扎堆灌爆, 不作主口径, 未核实)')
# 公告主口径: 548顺序不重叠篮子30种子逐日NAV中位(盯市插值构造未核实)
by_day = {}
for x in ev: by_day.setdefault(x['en'], []).append(x)
def basket_nav(seed):
    rng = np.random.default_rng(seed); cap = 1.0; free = -1; cur = None; ntr = 0
    nav = np.ones(len(idx))
    for k, t in enumerate(idx):
        if cur is not None and t == cur['ex']:
            cap *= 1 + cur['f']*(cur['r']-COST); cur = None
        if cur is None and t in by_day and t > free:
            lst = by_day[t]; cur = lst[int(rng.integers(len(lst)))]; free = cur['ex']; ntr += 1
            if cur['ex'] == t:
                cap *= 1 + cur['f']*(cur['r']-COST); cur = None
        nav[k] = cap*(1 + cur['f']*(Cf[t, cur['i']]/O[cur['en'], cur['i']]-1)) if cur is not None else cap
    return nav, ntr
anavs, antrs = [], []
for sd in range(30):
    nv, ntr = basket_nav(sd); anavs.append(nv); antrs.append(ntr)
anavs = np.array(anavs); ann_med = float(np.median(anavs[:, -1]))
print(f'ANN548 basket seeds=30 terminal_median={ann_med:.4f} target548=1.9259 diff={ann_med-1.9259:+.4f} '
      f'trades_median={np.median(antrs):.0f}')
assert abs(ann_med - 1.9259) < 0.0001, 'ANN548 basket replica failed, stop'
nav_ann = np.median(anavs, axis=0)
ann_main_r = np.empty(len(idx)); ann_main_r[0] = nav_ann[0]-1.0; ann_main_r[1:] = nav_ann[1:]/nav_ann[:-1]-1

# ---------- ISO 周聚合 (4235 同法) ----------
wk_key = []
for t in idx:
    iso = datetime.date.fromisoformat(days[t]).isocalendar()
    wk_key.append((iso[0], iso[1]))
weeks = sorted(set(wk_key)); wpos = {w: i for i, w in enumerate(weeks)}
wdays = np.zeros(len(weeks), int)
for k in wk_key: wdays[wpos[k]] += 1
def weekly(r):
    out = np.ones(len(weeks))
    for i, k in enumerate(wk_key): out[wpos[k]] *= (1+r[i])
    return out-1
names = ['W4', 'COLD62', 'ANN548']
WR = np.column_stack([weekly(w4_r), weekly(r62), weekly(ann_main_r)])
WR_SENS = np.column_stack([weekly(w4_r), weekly(r62), weekly(ann_r)])
yr = np.array([w[0] for w in weeks]); seg1, seg2 = yr <= 2023, yr >= 2024
print(f'WEEKS n_weeks={len(weeks)} first={weeks[0]} last={weeks[-1]} seg2021_2023={int(seg1.sum())} '
      f'seg2024_2026={int(seg2.sum())} weeks_lt3days={int((wdays<3).sum())}')
for i, nm in enumerate(names):
    for j in range(i+1, len(names)):
        print(f'CORR {nm}-{names[j]} pearson={np.corrcoef(WR[:,i], WR[:,j])[0,1]:+.4f} n={len(weeks)}')

def stats(r):
    nav = np.concatenate([[1.0], np.cumprod(1+r)])
    dd = float((nav/np.maximum.accumulate(nav)-1).min())
    sd = float(r.std(ddof=1)); t = float(r.mean()/(sd/np.sqrt(len(r)))) if sd > 0 else float('nan')
    return float(nav[-1]), dd, float(r.mean()*100), float(sd*100), t
def report(label, r):
    term, dd, mu, sd, t = stats(r)
    t1, d1, mu1, sd1, tt1 = stats(r[seg1]); t2, d2, mu2, sd2, tt2 = stats(r[seg2])
    print(f'LINE {label} n_weeks={len(r)} term={term:.4f} maxDD={dd:.4f} weekly_mean%={mu:+.4f} '
          f'weekly_sd%={sd:.4f} weekly_t={t:+.4f} win%={(r>0).mean()*100:.2f} zero_weeks={int((r==0).sum())} '
          f'min%={r.min()*100:+.4f} max%={r.max()*100:+.4f} '
          f'seg21_23_term={t1:.4f} seg21_23_maxDD={d1:.4f} seg21_23_t={tt1:+.4f} '
          f'seg24_26_term={t2:.4f} seg24_26_maxDD={d2:.4f} seg24_26_t={tt2:+.4f}')
    return term, dd, t, t1, t2
for i, nm in enumerate(names):
    report(f'SINGLE_{nm}', WR[:, i])
report('COMBO_MAIN3_1over3', WR.mean(axis=1))
report('COMBO_W4_COLD62_1over2', WR[:, [0, 1]].mean(axis=1))
report('COMBO_W4_ANN548_1over2', WR[:, [0, 2]].mean(axis=1))
report('COMBO_COLD62_ANN548_1over2', WR[:, [1, 2]].mean(axis=1))
report('SENS_SINGLE_ANN548_CASHSEQ', WR_SENS[:, 2])
report('SENS_COMBO_MAIN3_ANN_CASHSEQ', WR_SENS.mean(axis=1))
# 买入持有1/N对照: 期初等权不调仓, 周NAV=成分周NAV均值
navs = np.column_stack([np.concatenate([[1.0], np.cumprod(1+WR[:, i])]) for i in range(3)])
for label, cols in [('BH_MAIN3', [0, 1, 2]), ('BH_W4_COLD62', [0, 1]),
                    ('BH_W4_ANN548', [0, 2]), ('BH_COLD62_ANN548', [1, 2])]:
    nav = navs[:, cols].mean(axis=1)
    dd = float((nav/np.maximum.accumulate(nav)-1).min())
    # 段终值: 段末NAV/段始NAV(段始=上一段末周NAV, 首段始=1)
    k1 = int(seg1.sum())
    print(f'LINE {label} term={nav[-1]:.4f} maxDD={dd:.4f} seg21_23_term={nav[k1]/nav[0]:.4f} '
          f'seg24_26_term={nav[-1]/nav[k1]:.4f} end_weights=' +
          ','.join(f'{names[c]}={navs[-1,c]/navs[-1,cols].sum():.4f}' for c in cols))
print('NOTE 口径差异未核实: W4逐笔全仓+无离场周现金0(重叠资金占用未扣, 非真实组合); '
      'ANN548主口径为顺序不重叠篮子30种子日NAV中位(盯市插值/成本离场日扣/空仓现金, 构造未核实), 离场周全额复利版仅敏感性; '
      'COLD62为8槽组合30种子NAV中位序列; 三者波动/终值量级不可直接比, 1/N合成只读构造序列层面的终值/回撤/两段')
print('NOTE 未核实: 粗复权Cf前填vs精确复权; 涨停9.8%近似与真封板; fin_bs最新pubDate与epsTTM跨缺失季口径沿548冻结; '
      '周频回撤不含周内路径; 周t未做自相关调整; 未跑五线与奇偶分半, 不报过线候选')
print('formal_pass=0')
