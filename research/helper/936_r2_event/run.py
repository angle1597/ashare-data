#!/usr/bin/env python3
"""936 R2公告窄口: 事件后1/3/5/10日收益, 剔除同股重叠事件后按周t.
事件表=103冻结trades.csv(5227笔, 第一个可买开盘入场); 面板cache_full5_v2+bs_aligned_v2重算ret_h=C[exit_h]/O[entry]-1,
exit_h=entry+h收盘, 缺失/跌停收盘(Rday<=-9.5%)顺延(103口径). ret5/ret10与trades.csv逐笔对账.
重叠剔除(冻结1套, 零扫参): 合并两类按(entry_idx,category,code)排序, 同股保留首个,
其后事件若entry_idx<=上一保留事件exit10_idx则剔除(exit10缺失按entry+10), 四个持有期共用同一保留样本.
对照: 每事件同入场日合格池(前收>=3/PIT非ST/开盘有限/非一字涨停开盘)随机20只(seed936)同口径ret_h, 逐周差值t.
组合层仅持5锚点: 单票非重叠篮子30seeds(同日多信号随机取1).
"""
import os
import numpy as np, pandas as pd

CACHE = os.environ.get("CACHE", os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz"))
BS = os.environ.get("BS", os.path.expanduser("~/workspace/18w-work/bs_aligned_v2.npz"))
TRADES = os.environ.get("TRADES", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-103/103_announce_buy/trades.csv"))
HOLDS = [1, 3, 5, 10]; COSTS = [0.0025, 0.005, 0.01]

d = np.load(CACHE); O, C, H, L = [d[k].astype(float) for k in "OCHL"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(BS); isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
Rday = np.zeros((T, N)); Rday[1:] = Cf[1:] / Cf[:-1] - 1; Rday[~np.isfinite(Rday)] = 0
print(f"panel {T}x{N} {days[0]}..{days[-1]}")

def exit_idx(en, i, h):
    ex = en + h
    for _ in range(60):
        if ex >= T: return None
        if np.isfinite(C[ex, i]) and Rday[ex, i] > -0.095: return ex
        ex += 1
    return None

def ret_h(en, i, h):
    ex = exit_idx(en, i, h)
    if ex is None or not np.isfinite(O[en, i]) or O[en, i] <= 0: return np.nan, ex
    return float(C[ex, i] / O[en, i] - 1), ex

tr = pd.read_csv(TRADES, dtype={"code": str})
tr["code"] = tr.code.str.zfill(6)
tr["entry_idx"] = tr.entry_date.map(di); tr["stock_idx"] = tr.code.map(ci)
assert tr.entry_idx.notna().all() and tr.stock_idx.notna().all()
for h in HOLDS:
    rr = [ret_h(int(r.entry_idx), int(r.stock_idx), h) for r in tr.itertuples()]
    tr[f"r{h}"] = [x[0] for x in rr]; tr[f"exit{h}_idx"] = [x[1] if x[1] is not None else np.nan for x in rr]
for h in (5, 10):  # 103锚点对账
    both = tr.dropna(subset=[f"r{h}", f"ret{h}"])
    print(f"anchor ret{h}: n={len(both)} maxdiff={np.abs(both[f'r{h}']-both[f'ret{h}']).max():.3e} "
          f"gross_mean={both[f'r{h}'].mean():.6f} net05={both[f'r{h}'].mean()-0.005:.6f}")
tr["week"] = pd.to_datetime(tr.entry_date).dt.strftime("%G-W%V")
tr["year"] = tr.entry_date.str[:4].astype(int)
print(f"events total={len(tr)} by_cat={tr.category.value_counts().to_dict()} "
      f"entry {tr.entry_date.min()}..{tr.entry_date.max()} weeks={tr.week.nunique()}")

# ---- 重叠剔除 ----
tr = tr.sort_values(["entry_idx", "category", "code"]).reset_index(drop=True)
keep, last_exit = [], {}
for r in tr.itertuples():
    ex10 = r.exit10_idx if np.isfinite(r.exit10_idx) else r.entry_idx + 10
    if r.code in last_exit and r.entry_idx <= last_exit[r.code]:
        keep.append(False)
    else:
        keep.append(True); last_exit[r.code] = ex10
tr["keep"] = keep
kd = tr[tr.keep].copy(); dropped = tr[~tr.keep]
print(f"overlap_dedup: kept={len(kd)} dropped={len(dropped)} "
      f"kept_by_cat={kd.category.value_counts().to_dict()} dropped_by_cat={dropped.category.value_counts().to_dict()} "
      f"kept_weeks={kd.week.nunique()} kept_stocks={kd.code.nunique()}")

def wk_t(df, col):
    w = df.dropna(subset=[col]).groupby("week")[col].mean()
    t = float(w.mean() / (w.std(ddof=1) / np.sqrt(len(w)))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan
    return len(w), float(w.mean()), t

def show(df, label):
    for h in HOLDS:
        s = df[f"r{h}"].dropna()
        nw, wm, t = wk_t(df.assign(x=df[f"r{h}"] - 0.005), "x")
        nets = "/".join(f"{s.mean()-c:+.4%}" for c in COSTS)
        ts = "/".join(f"{wk_t(df.assign(x=df[f'r{h}']-c),'x')[2]:+.3f}" for c in COSTS)
        print(f"{label} h={h} n={len(s)} gross_mean={s.mean():+.4%} median={s.median():+.4%} win={(s>0).mean():.4f} "
              f"p10={s.quantile(.1):+.4%} p90={s.quantile(.9):+.4%} net_mean(0.25/0.5/1%)={nets} "
              f"weeks={nw} weekly_net05_mean={wm:+.4%} weekly_t(0.25/0.5/1%)={ts}")

print("== pre-dedup (103全样本) =="); show(tr, "ALL_pre")
print("== post-dedup 合并 =="); show(kd, "ALL")
for cat in ["ctrl_change", "earn_up"]:
    print(f"== post-dedup {cat} =="); show(kd[kd.category == cat], cat)

print("== 两段/逐年 (post-dedup合并, net0.5%均值) ==")
for h in HOLDS:
    seg = [kd[(kd.year <= 2023)][f"r{h}"].mean() - 0.005, kd[(kd.year >= 2024)][f"r{h}"].mean() - 0.005]
    nseg = [kd[kd.year <= 2023][f"r{h}"].notna().sum(), kd[kd.year >= 2024][f"r{h}"].notna().sum()]
    yr = " ".join(f"{y}:{kd[kd.year==y][f'r{h}'].mean()-0.005:+.4%}(n={kd[kd.year==y][f'r{h}'].notna().sum()})"
                  for y in range(2021, 2027))
    print(f"h={h} seg2021-23={seg[0]:+.4%}(n={nseg[0]}) seg2024-26={seg[1]:+.4%}(n={nseg[1]}) yearly {yr}")

# ---- 同日随机对照 ----
rng = np.random.default_rng(936)
elig_cache = {}
def eligible(t):
    if t not in elig_cache:
        prev, o = C[t - 1], O[t]; gap = o / prev - 1
        oneword = np.isfinite(H[t]) & (H[t] == L[t]) & (gap >= 0.095)
        elig_cache[t] = np.where(np.isfinite(prev) & (prev >= 3) & (~isST[t]) & np.isfinite(o) & (o > 0) & (~oneword))[0]
    return elig_cache[t]
rand = {h: [] for h in HOLDS}
for r in kd.itertuples():
    pool = eligible(int(r.entry_idx))
    picks = rng.choice(pool, size=min(20, len(pool)), replace=False)
    for h in HOLDS:
        vals = [ret_h(int(r.entry_idx), int(i), h)[0] for i in picks]
        rand[h].append(np.nanmean(vals) if np.isfinite(vals).any() else np.nan)
for h in HOLDS:
    kd[f"rand{h}"] = rand[h]; kd[f"diff{h}"] = kd[f"r{h}"] - kd[f"rand{h}"]
    nw, wm, t = wk_t(kd, f"diff{h}")
    print(f"control h={h} rand_gross_mean={kd[f'rand{h}'].mean():+.4%} diff_mean={kd[f'diff{h}'].mean():+.4%} "
          f"weekly_diff_mean={wm:+.4%} weekly_diff_t={t:+.3f} weeks={nw}")

# ---- 持5单票非重叠篮子 (post-dedup, P2组合锚点) ----
by_day = {}
for r in kd.dropna(subset=["r5"]).itertuples():
    by_day.setdefault(int(r.entry_idx), []).append((int(r.exit5_idx), float(r.r5), int(r.year)))
for cost in COSTS:
    finals, dds, ntaken, segs = [], [], [], {0: [], 1: []}
    for seed in range(30):
        rng2 = np.random.default_rng(seed); cap, free, eq = 1.0, -1, [1.0]
        fac = {0: 1.0, 1: 1.0}; taken = 0
        for en in sorted(by_day):
            if en <= free: continue
            ex, r, y = by_day[en][int(rng2.integers(0, len(by_day[en])))]
            cap *= 1 + r - cost; eq.append(cap); free = ex; taken += 1
            fac[0 if y <= 2023 else 1] *= 1 + r - cost
        eq = np.array(eq); finals.append(cap); ntaken.append(taken)
        dds.append(float((eq / np.maximum.accumulate(eq) - 1).min()))
        for k in segs: segs[k].append(fac[k])
    f = np.array(finals)
    print(f"basket_h5 cost={cost:.4f} final_median={np.median(f):.4f} p10={np.quantile(f,.1):.4f} p90={np.quantile(f,.9):.4f} "
          f"dd_median={np.median(dds):.4f} taken_median={int(np.median(ntaken))} "
          f"seg_median={np.median(segs[0]):.4f}/{np.median(segs[1]):.4f}")
print("trials: 1 frozen dedup rule x holds1/3/5/10 x costs3 + 1 random control(seed936) + basket30seeds; zero parameter scan")
