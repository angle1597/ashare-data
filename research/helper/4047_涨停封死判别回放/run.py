#!/usr/bin/env python3
"""4047 涨停封死判别回放: paper only, 诊断非策略, formal_pass=0.
冻结引擎=3071变体 (4010信号层+引擎逐字精简: 8槽等权+T+1收盘买+Hd=10+0.5%往返
+30种子+信号日候选>20爆发日不进槽); 先复现全期终值中位2.7307 assert.
候选两层: (A)入场候选pre=mask[t-1]&traded[t]&elig[t] (爆发日剔, luS过滤前)
(B)实际候选post=A&~luS[t] (引擎cand_lists口径). 入场日t收盘买.
近60交易日=面板窗末2026-11-30往前60个入场交易日.
分钟数据: 本地~/workspace/expert-lane-B/hfdata/**/*.parquet (HF试点, 72文件)
逐文件元数据统计max timestamp核覆盖; 候选股日有无分钟文件+日期是否在文件区间内.
另做分钟可覆盖窗 (分钟max日期往前60交易日) 内候选∩分钟票的真分钟回放子集.
日线代理口径 (明确标注代理非分钟回放): 开盘即封死proxy=open_gap>=9.5%
(open/昨收-1, 面板价比值, 复权口径未核实); 一字proxy=O=H=L=C且R>=9.5%;
收盘封死=luS (R>=9.5%&C>=H*0.999, 引擎原定义)=收盘买不可买.
阈值敏感性9.5/9.8/9.95%全报不挑. 试验计数=1诊断, 0新参数选优.
"""
import sys, os, time, pathlib, glob
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 信号层 (4010/3071 verbatim) ----------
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
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")

def cand_lists(s_, e_, pre=False):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if not pre: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i)))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

terms = []
for sd in range(30):
    eq, _ = run(sd, 0.005, s, e, cand_lists(s, e))
    terms.append(eq[-1])
med = float(np.median(terms))
print(f"REPLICA FULL med={med:.4f} target=2.7307")
assert abs(med - 2.7307) < 0.00005, "replica failed, stop"

# ---------- 分钟数据本地盘点 ----------
import pyarrow.parquet as pq
min_files = sorted(glob.glob(str(W/"expert-lane-B/hfdata/**/*.parquet"), recursive=True))
min_info = {}  # code6 -> (path, min_date, max_date)
for f in min_files:
    code = pathlib.Path(f).stem
    md = pq.ParquetFile(f).metadata
    # timestamp列index=2, 跨row group取min/max
    mins, maxs = [], []
    for g in range(md.num_row_groups):
        st = md.row_group(g).column(2).statistics
        if st is not None and st.has_min_max:
            mins.append(str(st.min)[:10]); maxs.append(str(st.max)[:10])
    if code not in min_info or max(maxs) > min_info[code][2]:
        min_info[code] = (f, min(mins), max(maxs))
all_max = max(v[2] for v in min_info.values()); all_min = min(v[1] for v in min_info.values())
print(f"MINUTE files={len(min_files)} uniq_codes={len(min_info)} span={all_min}..{all_max} "
      f"codes_max_ge_2026-08-01={sum(1 for v in min_info.values() if v[2]>='2026-08-01')}")

# ---------- 候选层与代理判别 ----------
code6 = [x[-6:] for x in syms]
gap = np.full_like(C, np.nan); gap[1:] = O[1:]/Cf[:-1]-1
oneword = traded & (np.abs(O-Cf) < 1e-9) & (np.abs(Hf-Lf) < 1e-9) & (R >= 0.095)

def layer_stats(cands, label):
    rows = [(t, int(i)) for t, ii in cands.items() for i in ii]
    n = len(rows)
    if n == 0:
        print(f"{label} n=0"); return rows
    g = np.array([gap[t, i] for t, i in rows]); lu = np.array([luS[t, i] for t, i in rows])
    ow = np.array([oneword[t, i] for t, i in rows]); rr = np.array([R[t, i] for t, i in rows])
    uniq = len(set(i for _, i in rows)); ndays = len(cands)
    print(f"{label} cand_stockdays={n} uniq={uniq} entry_days_with_cand={ndays} "
          f"gap_nan={int(np.isnan(g).sum())} gap_med={np.nanmedian(g):.4f} gap_p90={np.nanpercentile(g,90):.4f} gap_max={np.nanmax(g):.4f}")
    for th in (0.095, 0.098, 0.0995):
        op = g >= th
        print(f"{label} th={th} open_sealed_proxy={int(op.sum())} share={op.mean():.4f} "
              f"of_which_close_sealed_luS={int((op&lu).sum())} opened_by_close={int((op&~lu).sum())}")
    print(f"{label} oneword_proxy={int(ow.sum())} share={ow.mean():.4f} "
          f"close_sealed_luS={int(lu.sum())} share={lu.mean():.4f} "
          f"close_up_ge9.5_not_sealed={int(((rr>=0.095)&~lu).sum())}")
    return rows

# 近60交易日 (入场日 e-59..e)
pre60 = {t: ii for t, ii in cand_lists(e-59, e+1, pre=True).items()}
post60 = {t: ii for t, ii in cand_lists(e-59, e+1).items()}
burst60 = sum(1 for t in range(e-59, e+1) if int(mask[t-1].sum()) > 20)
print(f"LAST60 entry {days[e-59]}..{days[e]} trading_days=60 burst_signal_days_excluded={burst60}")
rows_pre60 = layer_stats(pre60, "LAST60_PRE")
rows_post60 = layer_stats(post60, "LAST60_POST")
# 不可买占比: pre中luS (收盘封死, 引擎已剔) ; 若按开盘买则open proxy
if rows_pre60:
    lu_n = sum(1 for t, i in rows_pre60 if luS[t, i])
    print(f"LAST60 unbuyable_close={lu_n}/{len(rows_pre60)} share={lu_n/len(rows_pre60):.4f} "
          f"(post层按构造=0, 引擎已剔)")

# 分钟覆盖核查: 近60候选
cov_file = sum(1 for t, i in rows_pre60 if code6[i] in min_info)
cov_date = sum(1 for t, i in rows_pre60 if code6[i] in min_info
               and min_info[code6[i]][1] <= days[t] <= min_info[code6[i]][2])
print(f"LAST60 minute_coverage pre cand={len(rows_pre60)} code_has_file={cov_file} date_in_file_span={cov_date} "
      f"minute_max={all_max} last60_start={days[e-59]}")

# ---------- 分钟可覆盖窗真回放子集 ----------
me = max(i for i, x in enumerate(days) if x <= all_max)
pre_m = cand_lists(me-59, me+1, pre=True)
rows_m = layer_stats(pre_m, f"MINWIN60_PRE({days[me-59]}..{days[me]})")
sub = [(t, i) for t, i in rows_m if code6[i] in min_info
       and min_info[code6[i]][1] <= days[t] <= min_info[code6[i]][2]]
print(f"MINWIN60 minute_subset cand_stockdays={len(sub)} uniq={len(set(i for _,i in sub))} "
      f"of_pre={len(rows_m)} share={len(sub)/max(len(rows_m),1):.4f}")
# 逐票读分钟: 首bar(09:30)价/昨分钟收盘, 前5分钟是否全>=昨收*1.095, 全天量
import pyarrow.compute as pc
by_code = {}
for t, i in sub: by_code.setdefault(code6[i], []).append((t, i))
n_replay = n_open_sealed_min = n_first_sealed = 0
for code, lst in sorted(by_code.items()):
    f = min_info[code][0]
    tab = pq.read_table(f, columns=['timestamp', 'open', 'close', 'volume'])
    ts = tab.column('timestamp').to_pylist()
    # 按日期索引首末bar
    import collections
    day_bars = collections.defaultdict(list)
    op = tab.column('open').to_pylist(); cl = tab.column('close').to_pylist(); vo = tab.column('volume').to_pylist()
    for k, x in enumerate(ts):
        day_bars[str(x)[:10]].append(k)
    sdays_sorted = sorted(day_bars)
    for t, i in lst:
        dt = days[t]
        if dt not in day_bars: continue
        prev = [x for x in sdays_sorted if x < dt]
        if not prev: continue
        prev_close = cl[day_bars[prev[-1]][-1]]
        ks = day_bars[dt]
        first_px = op[ks[0]]
        first5 = ks[:5]
        sealed5 = all(cl[k] >= prev_close*1.095 for k in first5)
        n_replay += 1
        n_first_sealed += int(first_px >= prev_close*1.095)
        n_open_sealed_min += int(sealed5)
        print(f"MINREPLAY {dt} {code} prev_min_close={prev_close} first_open={first_px} "
              f"gap={first_px/prev_close-1:.4f} first5_all_sealed={sealed5} "
              f"daily_gap_proxy={gap[t,i]:.4f} luS={bool(luS[t,i])} bars={len(ks)} vol_day={sum(vo[k] for k in ks)}")
print(f"MINREPLAY_SUMMARY replayed={n_replay} first_bar_sealed={n_first_sealed} "
      f"first5min_all_sealed={n_open_sealed_min} share={n_open_sealed_min/max(n_replay,1):.4f}")

# ---------- 全期逐年代理 (对照, 非近60) ----------
pre_all = cand_lists(s, e, pre=True)
from collections import defaultdict
yr = defaultdict(list)
for t, ii in pre_all.items():
    for i in ii: yr[days[t][:4]].append((t, int(i)))
for y in sorted(yr):
    rows = yr[y]; n = len(rows)
    op = sum(1 for t, i in rows if gap[t, i] >= 0.095)
    lu = sum(1 for t, i in rows if luS[t, i])
    ow = sum(1 for t, i in rows if oneword[t, i])
    print(f"YEAR_PROXY {y} pre_cand={n} open_sealed_proxy={op} share={op/n:.4f} "
          f"close_sealed_luS={lu} share={lu/n:.4f} oneword={ow} share={ow/n:.4f}")
rows_all = [r for v in yr.values() for r in v]; n = len(rows_all)
op = sum(1 for t, i in rows_all if gap[t, i] >= 0.095); lu = sum(1 for t, i in rows_all if luS[t, i])
print(f"ALL_PROXY pre_cand={n} open_sealed_proxy={op} share={op/n:.4f} close_sealed_luS={lu} share={lu/n:.4f}")

cov_all = sum(1 for t, i in rows_all if code6[i] in min_info
              and min_info[code6[i]][1] <= days[t] <= min_info[code6[i]][2])
print(f"ALL minute_coverage pre_cand={n} date_in_file_span={cov_all} share={cov_all/n:.4f}")
print("TRIALS configs=1 diagnostic; thresholds reported all, no selection; proxy!=minute replay")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
