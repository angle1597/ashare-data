#!/usr/bin/env python3
"""4721 62候选计数近20齐全日序列(续4716): maxH口径逐日候选数/elig/爆发日标记
至2026-12-08; 12-09后isST缺失核查, HOLD不入账纸面0/30.
逐条复刻4716/4001冻结引擎, 不改口径. formal_pass=0 trial=0, 不作买信号."""
import sys, os, pathlib, gzip, csv
from collections import Counter
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
W = pathlib.Path.home() / "workspace"

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---- 4001/3071/4716冻结引擎逐条复刻 ----
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1  # maxH口径(4712纠正)
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
Pr, Pa, Po = pct(r20), pct(amt20), pct(off60)
mask = elig & (Pr > 0.6) & (Pa <= 0.2) & (Po <= 0.2)

# ---- 近20齐全日序列(末日=cache/bs同轴末日) ----
t = T - 1
print(f"LATEST_COMPLETE_DAY {days[t]} index={t} (cache/bs同轴末日, isST齐全至此日)")
idx20 = list(range(T-20, T))
print(f"SERIES20 range={days[idx20[0]]}..{days[idx20[-1]]} ndays={len(idx20)} burst_rule=candidates>20")
counts, eligs = [], []
for i in idx20:
    c = int(mask[i].sum()); e = int(elig[i].sum())
    counts.append(c); eligs.append(e)
    codes = [syms[j] for j in np.where(mask[i])[0]]
    print(f"DAY {days[i]} elig={e} candidates={c} burst_gt20={int(c>20)} luS_cand={int(luS[i][mask[i]].sum()) if c else 0} codes={codes}")
counts = np.array(counts); eligs = np.array(eligs)
print(f"SERIES20_STATS cand_total={counts.sum()} cand_mean={counts.mean():.4f} cand_median={np.median(counts):.1f} cand_min={counts.min()} cand_max={counts.max()} zero_days={int((counts==0).sum())} burst_days={int((counts>20).sum())} elig_min={eligs.min()} elig_max={eligs.max()} elig_last={eligs[-1]}")
# 与4716对照: 末日elig2822/候选3, 近10计数串
recent10 = " ".join(f"{days[i]}:{int(mask[i].sum())}" for i in range(T-10, T))
ref10 = "2026-11-25:2 2026-11-26:0 2026-11-27:2 2026-11-30:0 2026-12-01:5 2026-12-02:2 2026-12-03:3 2026-12-04:0 2026-12-07:1 2026-12-08:3"
print(f"RECENT10 {recent10}")
print(f"COMPARE4716 last_elig={eligs[-1]} ref=2822 last_cand={counts[-1]} ref=3 recent10_match={int(recent10==ref10)}")

# ---- 12-09后isST缺失核查: data-3y流式计数(只数>2026-12-08), 同4716 ----
f = W/"data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows, miss = Counter(), Counter()
with gzip.open(f, 'rt', newline='') as fh:
    rd = csv.DictReader(fh)
    print(f"DATA3Y header={rd.fieldnames}")
    for row in rd:
        dt = row['date'][:10]
        if dt > '2026-12-08':
            rows[dt] += 1
            if row.get('isST') in (None, '', 'nan', 'NaN'): miss[dt] += 1
for dt in sorted(rows):
    print(f"POST1208 {dt} rows={rows[dt]} isST_missing={miss[dt]}")
print(f"POST1208 days={len(rows)} total_rows={sum(rows.values())} total_isST_missing={sum(miss.values())}")
print("HOLD 2026-12-09后cache/bs同轴输入不存在且data-3y isST缺失(见上), fail-closed不入账; 财报不亏未核实(4001无财报字段); T+1入场复核未核实")
print(f"SUMMARY series20={days[idx20[0]]}..{days[idx20[-1]]} cand_total={counts.sum()} burst_days={int((counts>20).sum())} last_day={days[t]} last_elig={eligs[-1]} last_cand={counts[-1]} paper=0/30 formal_pass=0 trial=0")
