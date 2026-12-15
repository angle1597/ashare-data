#!/usr/bin/env python3
"""4243 高换手Q5排除过滤对62/W4的预注册检验(formal_pass=0, 只作排除不调参)。
预注册固定一格(跑前写死, 不扫分位/阈值): 信号日t的turn在当日资格池内分位>0.80(Q5)者剔除,
 其余全部不变。资格池=4231口径: 主板&有成交(C有限&V>0)&非ST(isST[t])&Cf>=3&turn有限>0;
 分位=(当日升序名次+0.5)/池大小。turn缺失/不在池内者按'其余不变'保留并单独计数。
62=爆发日变体冻结口径(4222 verbatim信号层+8槽引擎, 先复现30种子终值中位2.7307不过停下);
 爆发日判定用过滤前候选数>20(其余不变), Q5只从入场候选里剔。指标: 30种子终值/最大回撤
 (日频组合市值曲线峰谷)/周t(ISO周末市值周收益t)/笔数, 报中位与p10/p90。
W4=4219中心格(data-3y, 首板&rp60<=0.5&PIT非ST&C>=3&gap[-4%,-3%], t+1开盘买t+2收盘卖
 扣0.5%, 先复现n=110不过停下); turn分位由cache面板同口径资格池映射(date,code)。
 指标: n/净均值/终值(逐笔连乘, 非组合)/最大回撤(逐笔连乘曲线峰谷)/周t(4219口径:
 入场ISO周内等权net均值的t)/胜率。另报被剔子集统计作诊断, 不据此调参。
试验计数=2(62/W4各一格预注册排除); 不跑五线与奇偶分半, 不报过线候选, formal_pass=0。
数据源仅本地 cache_full5_v2.npz+bs_aligned_v2.npz+daily_bs.parquet(turn)+data-3y csv.gz。"""
import warnings, hashlib, datetime, pathlib, sys, os
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))  # numpy1.26.4+pyarrow, 同4222基线环境
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from collections import defaultdict
W = pathlib.Path.home() / "workspace"
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:16]
print('SHA cache_full5_v2', sha(W/"18w-work/data/cache_full5_v2.npz"),
      'bs_aligned_v2', sha(W/"18w-work/bs_aligned_v2.npz"),
      'daily_bs', sha(W/"18w-work/data/daily_bs.parquet"),
      'data3y', sha(W/"data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
print('PREREG 固定一格: 信号日turn在当日4231资格池分位>0.80剔除, 其余不变; turn缺失保留计数; trial_count=2')
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bsa = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bsa['days']] and syms == [str(s) for s in bsa['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bsa['isST'].astype(float).copy(); T, N = C.shape
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
# ---- turn + 当日资格池分位 (4231口径) ----
bsp = pd.read_parquet(W/"18w-work/data/daily_bs.parquet", columns=['date','code','turn'])
bsp['sym'] = bsp['code'].str.replace('.', '', regex=False)
didx = {x: i for i, x in enumerate(days)}; sidx = {s: i for i, s in enumerate(syms)}
bsp = bsp[bsp['date'].isin(didx) & bsp['sym'].isin(sidx)]
turn = np.full((T, N), np.nan)
turn[bsp['date'].map(didx).values, bsp['sym'].map(sidx).values] = bsp['turn'].values.astype(float)
turnpct = np.full((T, N), np.nan); pool_n = np.zeros(T, int)
for t in range(T):
    pool = main & traded[t] & (ISST[t] < 0.5) & (Cf[t] >= 3) & np.isfinite(turn[t]) & (turn[t] > 0)
    ii = np.where(pool)[0]; pool_n[t] = len(ii)
    if len(ii):
        o = np.argsort(np.argsort(turn[t, ii])); turnpct[t, ii] = (o + 0.5) / len(ii)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} turn_rows_aligned={len(bsp)} "
      f"pool/day median={np.median(pool_n[pool_n>0]):.0f}")

def maxdd(curve):
    curve = np.asarray(curve, float); peak = np.maximum.accumulate(curve)
    return float(np.max(1 - curve/peak)) if len(curve) else float('nan')
def week_t_from_curve(curve, day_idx):
    """ISO周末市值 -> 周收益 -> 单样本t (首周对初始1.0)。"""
    last = {}
    for v, t in zip(curve, day_idx):
        k = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; last[k] = v
    vals = np.array([last[k] for k in sorted(last)])
    rets = vals[1:]/vals[:-1] - 1
    if len(rets) < 3 or rets.std(ddof=1) == 0: return len(rets), float('nan')
    return len(rets), float(rets.mean()/(rets.std(ddof=1)/np.sqrt(len(rets))))

# ================= 62 爆发日变体 (4222 verbatim 信号层) =================
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
base_cands, filt_cands = {}, {}
n_cand = n_q5 = n_missing = 0; excl_fwd, kept_fwd = [], []
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue          # 爆发日: 过滤前计数, 其余不变
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if not len(ii): continue
    base_cands[t] = ii
    tp = turnpct[t-1, ii]                            # 信号日 t-1 的 turn 分位
    keep = ~(np.isfinite(tp) & (tp > 0.80))
    n_cand += len(ii); n_q5 += int((~keep).sum()); n_missing += int((~np.isfinite(tp)).sum())
    if keep.any(): filt_cands[t] = ii[keep]
    if t+10 <= e:                                    # 诊断: 入场收盘->+10日收盘净收益
        fwd = P[t+10, ii]/P[t, ii] - 1 - 0.005
        excl_fwd += list(fwd[~keep]); kept_fwd += list(fwd[keep])
print(f"62_FUNNEL window={days[s]}..{days[e]} entry_days_base={len(base_cands)} entry_days_filt={len(filt_cands)} "
      f"cand_total={n_cand} q5_excluded={n_q5}({n_q5/n_cand*100:.2f}%) turn_missing_kept={n_missing}")
for lab, arr in [('excluded_Q5', excl_fwd), ('kept', kept_fwd)]:
    a = np.array(arr)
    print(f"62_DIAG {lab} n={len(a)} fwd10_net_mean%={a.mean()*100:+.4f} median%={np.median(a)*100:+.4f} win%={(a>0).mean()*100:.2f}")

def run62(seed, cands):
    """4222 8槽引擎 + 日频市值曲线(终值须与原引擎一致)。"""
    rng = np.random.default_rng(seed); K, Hd, cost = 8, 10, 0.005
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    ntr = 0; curve = []; cidx = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - cost); hold[j] = -1; ntr += 1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                if cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        curve.append(float(v.sum())); cidx.append(t)
    return curve[-1], maxdd(curve), week_t_from_curve(curve, cidx), ntr

res62 = {}
for lab, cands in [('BASE', base_cands), ('Q5EXCL', filt_cands)]:
    rows = [run62(sd, cands) for sd in range(30)]
    term = np.array([r[0] for r in rows]); dd = np.array([r[1] for r in rows])
    wt = np.array([r[2][1] for r in rows]); nwk = rows[0][2][0]; ntr = np.array([r[3] for r in rows])
    res62[lab] = (term, dd, wt, ntr)
    print(f"62_{lab} seeds=30 terminal_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} p90={np.percentile(term,90):.4f} "
          f"maxDD_med%={np.median(dd)*100:.2f} p10%={np.percentile(dd,10)*100:.2f} p90%={np.percentile(dd,90)*100:.2f} "
          f"week_t_med={np.median(wt):+.4f} p10={np.percentile(wt,10):+.4f} p90={np.percentile(wt,90):+.4f} n_weeks={nwk} trades_med={np.median(ntr):.0f}")
assert abs(np.median(res62['BASE'][0]) - 2.7307) < 0.0001, "62 replica failed, stop"
tb, tf = res62['BASE'], res62['Q5EXCL']
print(f"62_DELTA terminal_med {np.median(tb[0]):.4f}->{np.median(tf[0]):.4f} ({np.median(tf[0])-np.median(tb[0]):+.4f}) "
      f"maxDD_med% {np.median(tb[1])*100:.2f}->{np.median(tf[1])*100:.2f} ({(np.median(tf[1])-np.median(tb[1]))*100:+.2f}pp) "
      f"week_t_med {np.median(tb[2]):+.4f}->{np.median(tf[2]):+.4f} trades_med {np.median(tb[3]):.0f}->{np.median(tf[3]):.0f} "
      f"seed_terminal_up={int((tf[0]>tb[0]).sum())}/30 seed_dd_down={int((tf[1]<tb[1]).sum())}/30 seed_week_t_up={int((tf[2]>tb[2]).sum())}/30")

# ================= W4 中心格 (4219 verbatim) + turn分位映射 =================
SRC = W/"data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df = pd.read_csv(SRC, usecols=["date","code","open","close","isST"], dtype={"code": str})
df["code"] = df["code"].str.zfill(6); ddays = sorted(df["date"].unique())
def piv(c): return df.pivot(index="date", columns="code", values=c).reindex(ddays)
C3, O3, IS3 = piv("close"), piv("open"), piv("isST"); codes = list(C3.columns)
ret3 = C3/C3.shift(1)-1; limit = (ret3 >= 0.098).fillna(False)
lo60 = C3.rolling(60, min_periods=60).min(); hi60_3 = C3.rolling(60, min_periods=60).max()
rp60 = (C3-lo60)/(hi60_3-lo60).replace(0, np.nan); Cv, Ov = C3.values, O3.values
code6_to_j = {sym[-6:]: j for j, sym in enumerate(syms)}
cand = []
for ti in range(2, len(ddays)-2):
    lim = limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    ok = lim & (IS3.iloc[ti].values == 0) & (Cv[ti] >= 3)
    rp = rp60.iloc[ti].values; ok2 = ok & np.isfinite(rp) & (rp <= 0.5)
    gap = Ov[ti+1]/Cv[ti]-1
    band = ok2 & np.isfinite(gap) & (gap >= -0.04) & (gap <= -0.03)
    for j in np.where(band)[0]:
        c1, c2 = Ov[ti+1, j], Cv[ti+2, j]
        if not all(np.isfinite(x) and x > 0 for x in (c1, c2)): continue
        sig_day, code = ddays[ti], codes[j]
        tp = turnpct[didx[sig_day], code6_to_j[code]] if sig_day in didx and code in code6_to_j else np.nan
        cand.append(dict(entry=ddays[ti+1], code=code, net=float(c2/c1-1)-0.005, tp=float(tp)))
cand.sort(key=lambda x: (x["entry"], x["code"]))
print(f"W4_DATA rows={len(df)} days={len(ddays)} {ddays[0]}..{ddays[-1]} center_n={len(cand)} (须复现4219 n=110)")
assert len(cand) == 110, "W4 replica failed, stop"
def w4stats(lab, rows):
    net = np.array([r["net"] for r in rows]); n = len(rows)
    byw = defaultdict(list)
    for r in rows: byw[datetime.date.fromisoformat(r["entry"]).isocalendar()[:2]].append(r["net"])
    m = np.array([np.mean(v) for v in byw.values()]); Wk = len(m)
    wt = float(m.mean()/(m.std(ddof=1)/np.sqrt(Wk))) if Wk > 1 and m.std(ddof=1) > 0 else float('nan')
    curve = np.cumprod(1+net) if n else np.array([])
    print(f"W4_{lab} n={n} net_mean%={net.mean()*100:+.4f} terminal={curve[-1]:.4f}x maxDD%={maxdd(curve)*100:.2f} "
          f"week_t={wt:+.4f} weeks={Wk} win%={(net>0).mean()*100:.2f}")
    return dict(n=n, mean=float(net.mean()), term=float(curve[-1]), dd=maxdd(curve), wt=wt)
wb = w4stats('BASE', cand)
kept = [r for r in cand if not (np.isfinite(r["tp"]) and r["tp"] > 0.80)]
excl = [r for r in cand if np.isfinite(r["tp"]) and r["tp"] > 0.80]
miss = [r for r in cand if not np.isfinite(r["tp"])]
print(f"W4_FUNNEL q5_excluded={len(excl)}({len(excl)/len(cand)*100:.2f}%) turn_missing_kept={len(miss)} kept={len(kept)}")
wf = w4stats('Q5EXCL', kept)
if excl: w4stats('EXCLUDED_Q5_DIAG', excl)
print(f"W4_DELTA n {wb['n']}->{wf['n']} net_mean% {wb['mean']*100:+.4f}->{wf['mean']*100:+.4f} "
      f"terminal {wb['term']:.4f}->{wf['term']:.4f} maxDD% {wb['dd']*100:.2f}->{wf['dd']*100:.2f} week_t {wb['wt']:+.4f}->{wf['wt']:+.4f}")
print("NOTE 62终值/回撤/周t为30种子中位(随机选股), W4终值为逐笔连乘非组合模拟(同日多笔/重叠未做资金约束), 两者终值不可横比; "
      "62周t=组合周收益t, W4周t=周内等权net均值t, 口径不同只作各自前后对照。")
print("NOTE 未核实: 粗复权vs精确复权; turn为baostock口径; W4涨停>=9.8%近似/开盘代理竞价滑点; 入场成交可行性仅代理。")
print("formal_pass=0")
