#!/usr/bin/env python3
# 5612 纸面跟踪对账 (engine verbatim from 5601 head; reconciliation appended)
"""5601 62冷门池冻结规则逐年净值曲线与0.25/0.5/1%三档成本终值。
引擎逐字复用5592_task/run.py前段(62冻结规则引擎/数据SHA门/窗口2021-01-04..2026-11-30/8槽/爆发日候选>20不进槽/信号次日收盘买持10日/跌停停牌顺延/30种子),不改规则;仅追加逐年统计段。
基线臂=含>=3过滤的冻结规则(mask_base/elig_base/cands_base)。
逐年:年末净值(该年最后交易日eq,2026为2026-11-30)30种子中位/p10/p90;当年子乘积=年末/上年末(2021上年末=1.0)逐种子后中位/p10/p90;当年最大回撤=年内逐日eq相对年内迄今峰值(含上年末净值作年首峰值种子)最小值,逐种子后中位/p10/p90。
formal_pass=0,不报过线。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

cands_base = cand_lists62(mask_base, elig_base)
cands_np = cand_lists62(mask_np, elig_np)

# ================= 5612 reconciliation (appended; engine above verbatim) =================
import csv, gzip, re
# 1) engine assert reproduce 5601/5592 baseline @0.5%
terms = []
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    terms.append(eq[-1])
med = float(np.median(terms))
print(f'ENGINE pool={pool_count(cands_base)} terminal_med@0.5%={med:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}')
assert abs(med - 2.7307) < 5e-5, med
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK')

# 2) booked paper ledger: empty by construction of HOLD (5550: 18 candidate-instances, 0 booked;
#    5530/5398 sz001234 hypothetical mark NOT counted). No position is invented here.
booked = []  # (symbol, entry_date, entry_close, shares) -- paper 0/30 HOLD
print(f'BOOKED positions={len(booked)} paper=0/30 HOLD')
for pos in booked:  # vacuous: T+1 sellable / PnL loop never runs on an empty book
    print('BOOKED_ROW', pos)
print('BOOKED_T1_SELLABLE none (empty book; no sellable date, no PnL to verify)')

# 3) close-data cross-check of the only hypothetical mark (sz001234, NOT booked) vs 5398
p = W/'data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
gap_rows = gap_isst_empty = 0; gap_dates = set(); rows = {}
with gzip.open(p, 'rt') as f:
    for row in csv.DictReader(f):
        d = row['date']
        if '2026-12-09' <= d <= '2026-12-16':
            gap_rows += 1; gap_dates.add(d)
            if row['isST'] == '': gap_isst_empty += 1
        if row['symbol'] == 'sz001234' and d >= '2026-12-07':
            rows[d] = row
print(f'GAP 2026-12-09..12-16 rows={gap_rows} isST_empty={gap_isst_empty} dates={sorted(gap_dates)}')
assert gap_rows == 19146 and gap_isst_empty == 19146
exp_close = {'2026-12-08':19.96,'2026-12-09':19.72,'2026-12-10':20.15,'2026-12-11':20.54,
             '2026-12-14':20.50,'2026-12-15':20.16,'2026-12-16':19.92}  # 5398 ledger
for d, c in exp_close.items():
    got = float(rows[d]['close']); assert abs(got-c) < 1e-9, (d, got, c)
    print(f'HYPOTHETICAL sz001234 {d} close={got:.2f} isST={rows[d]["isST"]!r} source={rows[d]["source"]} (not booked)')
gross = float(rows['2026-12-16']['close'])/19.96 - 1
print(f'HYPOTHETICAL sz001234 entry=2026-12-08 close=19.96 mark_2026-12-16=19.92 gross={gross:+.4f} net@0.5%={gross-0.005:+.4f} NOT_COUNTED')
assert abs(gross - (-0.0020)) < 5e-5
# T+1: hypothetical close-buy 12-08 -> earliest sellable next trading day 12-09; scheduled exit entry+10td beyond data end
tdays = sorted(rows)
print(f'T1 hypothetical earliest_sellable=2026-12-09 (entry 12-08 close-buy, T+1) scheduled_exit=entry+10td beyond 2026-12-16 data end, exact date unverified, deferral needs dnS/isST -> HOLD')
dn_sealed = [d for d in exp_close if float(rows[d]['close']) <= float(rows[d]['low'])*1.001
             and float(rows[d]['close'])/float(rows[d]['prev_close'])-1 <= -0.095]
print(f'DN_SEALED_PRICE_ONLY sz001234 12-08..12-16 days={dn_sealed} (price check only; isST gap, not a sellability verdict)')

# 4) DAILY consistency: HOLD 0/30 statements present, 5550 line present, no booked>0 claim
for fn in ('DAILY_2026-12-16.md', 'DAILY_2026-12-17.md'):
    txt = (W/fn).read_text()
    print(f'DAILY {fn} count_0/30={txt.count("0/30")} count_HOLD={txt.count("HOLD")}')
txt17 = (W/'DAILY_2026-12-17.md').read_text()
assert '5550 对账18只次0入账一致' in txt17
assert '62/548/632 纸面 HOLD 0/30' in txt17
print('DAILY_CHECK 5550_18instances_0booked + HOLD_0/30 present in DAILY_2026-12-17 OK')
r5398 = (W/'5398_task/report.md').read_text()
assert '不等于纸面已入账' in r5398 and '0/30' in r5398
print('CHECK_5398 hypothetical_not_booked + 0/30 OK')

print('UNVERIFIED: booked PnL/T+1 sellable (empty book, nothing to verify); 12-09..12-16 PIT isST/amount (19146 rows empty); slot occupancy/random draw; actual queue/slippage; scheduled exit calendar date & deferral; 548/632 paper books (also 0/30, not re-audited here); control group & rolling OOS not rerun')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5612')
