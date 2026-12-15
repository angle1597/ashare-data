#!/usr/bin/env python3
"""4716 62影子候选maxH口径重算至2026-12-08(续4712): 逐条复刻4001冻结引擎,
与4001三只逐值对照; 12-09后isST缺失核查(data-3y流式计数), HOLD不入账纸面0/30.
formal_pass=0 trial=0, 不作买信号."""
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

# ---- 4001/3071冻结引擎逐条复刻 ----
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

t = T - 1
print(f"LATEST_COMPLETE_DAY {days[t]} index={t} (cache/bs同轴末日, isST齐全至此日)")
steps = [("universe_all_syms", np.ones(N, bool)), ("main_board_prefix", main),
         ("traded_today", traded[t]), ("listed_ge_120d_nhist", nhist[t] >= 120),
         ("price_ge_3", Cf[t] >= 3), ("non_ST_PIT_isST_lt_0.5", ISST[t] < 0.5),
         ("no_abs_daily_gt25pct_bad60_eq0", bad60[t] == 0),
         ("finite_r20_off60_amt20_gt0", np.isfinite(r20[t]) & np.isfinite(off60[t]) & (amt20[t] > 0))]
cur = np.ones(N, bool); prev = N
for name, cond in steps:
    cur = cur & cond; now = int(cur.sum())
    print(f"FUNNEL {name} remain={now} removed={prev-now}"); prev = now
assert int(cur.sum()) == int(elig[t].sum())
print(f"FUNNEL elig_total remain={int(elig[t].sum())}")
cur2 = elig[t].copy(); prev = int(cur2.sum())
for name, cond in [("r20_pct_gt_0.6", Pr[t] > 0.6), ("amt20_pct_le_0.2", Pa[t] <= 0.2), ("off60_pct_le_0.2", Po[t] <= 0.2)]:
    cur2 = cur2 & cond; now = int(cur2.sum())
    print(f"FUNNEL {name} remain={now} removed={prev-now}"); prev = now
cand = np.where(mask[t])[0]
print(f"CANDIDATES mask_count={len(cand)} burst_gt20={int(len(cand)>20)} codes={[syms[i] for i in cand]}")
print(f"LIMITUP_SEALED_SIGNAL_DAY luS_count={int(luS[t,cand].sum())} (T+1复核未核实, 入场日不在缓存)")
print("RECENT_CAND_COUNTS " + " ".join(f"{days[i]}:{int(mask[i].sum())}" for i in range(max(0,T-10), T)))
for i in cand:
    print(f"CAND {syms[i]} price={Cf[t,i]:.2f} r20={r20[t,i]:+.4f} r20_pct={Pr[t,i]:.4f} amt20={amt20[t,i]:.0f} amt20_pct={Pa[t,i]:.4f} off60={off60[t,i]:+.4f} off60_pct={Po[t,i]:.4f} luS={int(luS[t,i])} isST={ISST[t,i]:.0f} nhist={int(nhist[t,i])}")

# ---- 与4001三只逐值对照(4001 output.txt CAND行原值) ----
ref = {  # code: price,r20,r20_pct,amt20,amt20_pct,off60,off60_pct
 'sh603900': (5.05,-0.0525,0.6044,415847,0.1618,-0.3841,0.1001),
 'sz001234': (19.96,-0.0399,0.6568,422402,0.1671,-0.4362,0.0519),
 'sz002999': (5.24,-0.0473,0.6285,371462,0.1288,-0.3531,0.1504)}
idx = {s:i for i,s in enumerate(syms)}
allmatch = set(syms[i] for i in cand) == set(ref)
for code, rv in ref.items():
    i = idx[code]
    got = (round(float(Cf[t,i]),2), round(float(r20[t,i]),4), round(float(Pr[t,i]),4),
           round(float(amt20[t,i])), round(float(Pa[t,i]),4), round(float(off60[t,i]),4), round(float(Po[t,i]),4))
    m = got == rv; allmatch &= m
    print(f"COMPARE {code} got={got} ref4001={rv} match={int(m)}")
print(f"COMPARE_ALL match={int(allmatch)} candidate_set_equal={int(set(syms[i] for i in cand)==set(ref))}")

# ---- 12-09后isST缺失核查: data-3y流式计数(只数>2026-12-08) ----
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
print(f"SUMMARY signal_day={days[t]} candidates={len(cand)} elig={int(elig[t].sum())} burst_gt20={int(len(cand)>20)} compare4001_match={int(allmatch)} paper=0/30 formal_pass=0 trial=0")
