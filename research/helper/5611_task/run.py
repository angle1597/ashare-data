#!/usr/bin/env python3
"""5611 纸面跟踪账本落地:62当前候选逐只写入paper_ledger.csv(日期/名称/入场价/是否涨停买不进),每日09:32追加,不得回填改价。
引擎逐字复用5601_task/run.py前段(62冻结规则引擎/数据SHA门/窗口2021-01-04..2026-11-30/8槽/爆发日候选>20不进槽/信号次日收盘买持10日/顺延/30种子),不改规则;assert复现基线终值中位@0.5% 2.7307。
账本口径:只写本地最新可核实入场日的当前候选(v2数组末日2026-12-08,信号2026-12-07,isST/价格可核实);此前历史候选不回填。
2026-12-09起isST/amount缺口未解(5555/5560结论),缺口交易日只写HOLD/未核实行,候选/名称/入场价留空,不得回填编价;纸面HOLD 0/30,当前候选亦不计入纸面计数。
追加协议:append-only,已存在行永不改写(同键已存在则跳过),每日09:32只追加当日行;缺口解除后从解除日起续写,不补缺口日。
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
# diagnostic D: noprice universe/mask/burst unchanged, drop lt3 at entry only
print(f'62 pool baseline={pool_count(cands_base)} noprice={pool_count(cands_np)}', flush=True)


# ================= 5611 paper ledger (appended; engine above verbatim) =================
import csv, pathlib as _pl
# assert reproduce 5601 baseline key number (30 seeds @0.5%)
_terms = []
for _sd in range(30):
    _eq, _tr = run62(_sd, cands_base, 0.005)
    _terms.append(float(_eq[-1]))
_med = float(np.median(_terms))
print(f'BASELINE cost=0.0050 terminal_med={_med:.4f} p10={np.percentile(_terms,10):.4f} p90={np.percentile(_terms,90):.4f}', flush=True)
assert abs(_med - 2.7307) < 5e-5, _med
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)

# latest verifiable entry day = last day of v2 arrays (isST/price present); frozen backtest window ends 2026-11-30 (e)
t_last = T - 1
print(f'VERIFIABLE last_day={days[t_last]} signal_day={days[t_last-1]} frozen_window_end={days[e]}', flush=True)
assert days[t_last] == '2026-12-08'
sig_n = int(mask_base[t_last-1].sum())
mm = mask_base[t_last-1] & traded[t_last] & elig_base[t_last]
cand_idx = [int(i) for i in np.where(mm)[0]]
sealed_idx = [i for i in cand_idx if luS[t_last, i]]
print(f'FUNNEL signal_mask={sig_n} burst_gate_gt20={sig_n>20} cand_incl_sealed={len(cand_idx)} sealed_unbuyable={len(sealed_idx)} cand_buyable={len(cand_idx)-len(sealed_idx)}', flush=True)
# next signal (for 2026-12-09 entry) exists but entry day is in isST/amount gap -> not written as candidate
print(f'NEXT_SIGNAL mask_on_{days[t_last]}={int(mask_base[t_last].sum())} entry_day_in_gap=HOLD_not_written', flush=True)

# names from meta.csv (current name snapshot, not PIT name; missing -> 未核实)
names = {}
_meta = WORK / 'data' / 'meta.csv'
with open(_meta, newline='', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        names[row['code'].replace('.', '')] = row['name']
print(f'NAMES meta_rows={len(names)}', flush=True)

HEADER = ['日期','信号日','代码','名称','入场价','是否涨停买不进','状态','计入纸面计数','备注']
rows = []
if sig_n > 20:
    rows.append([days[t_last], days[t_last-1], '', '', '', '未核实', 'HOLD_爆发日不进槽', '0',
                 f'信号日候选{sig_n}>20爆发门不进槽;纸面HOLD 0/30'])
elif not cand_idx:
    rows.append([days[t_last], days[t_last-1], '', '', '', '未核实', 'HOLD_无候选', '0',
                 '最新可核实入场日无62候选;纸面HOLD 0/30'])
else:
    for i in cand_idx:
        sealed = bool(luS[t_last, i])
        rows.append([days[t_last], days[t_last-1], syms[i], names.get(syms[i], '未核实'),
                     f'{Cf[t_last, i]:.2f}', '是' if sealed else '否',
                     'HOLD_未计入纸面计数', '0',
                     '62当前候选(信号次日收盘价);2026-12-09起isST/amount缺口未解,离场不可核实,纸面HOLD 0/30,不计入计数;名称为meta.csv现名快照非PIT名'])
# gap trading days per data-3y/manifest.md increments (sina prices exist but isST/amount/turnover blank) -> HOLD only, no backfill
GAP_DAYS = ['2026-12-09','2026-12-10','2026-12-11','2026-12-14','2026-12-15','2026-12-16']
for gd in GAP_DAYS:
    rows.append([gd, '', '', '', '', '未核实', 'HOLD_isST_amount缺口', '0',
                 '缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30'])
for r in rows:
    print('LEDGER_ROW ' + ','.join(r), flush=True)

ledger = _pl.Path(__file__).resolve().parent / 'paper_ledger.csv'
existing_keys = set(); existing_lines = []
if ledger.exists():
    existing_lines = ledger.read_text(encoding='utf-8').splitlines()
    assert existing_lines and existing_lines[0].split(',') == HEADER, 'ledger header mismatch, refuse to rewrite'
    for ln in existing_lines[1:]:
        if ln.strip():
            p = ln.split(',')
            existing_keys.add((p[0], p[2], p[6]))
appended = 0; skipped = 0
with open(ledger, 'a', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    if not existing_lines:
        w.writerow(HEADER)
    for r in rows:
        if (r[0], r[2], r[6]) in existing_keys:
            skipped += 1  # append-only: never rewrite/reprice existing row
        else:
            w.writerow(r); appended += 1
print(f'LEDGER path={ledger.name} appended={appended} skipped_existing={skipped} total_rows={len(rows)}', flush=True)
print('PAPER_COUNT 0/30 HOLD')
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5611')
