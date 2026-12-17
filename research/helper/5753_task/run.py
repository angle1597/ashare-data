#!/usr/bin/env python3
"""5753 62冻结涨停买不进/跌停卖不出宽松vs冻结vs严格处理对照;复用5751/5603前段冻结引擎(SHA门/窗口/8槽/30种子),不改冻结规则,只换封死/停牌处理臂。formal_pass=0。"""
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


# ================= 5753 loose vs frozen vs strict limit-up/down handling (62 frozen) =================
# Existing handling verified from repo reports 5604/5613/5614 + engine above:
#  entry: cand_lists62 drops entry-day close-sealed limit-up (luS: traded & R>=9.5% & Cf>=Hf*0.999);
#         entry also requires traded[t] & elig[t] (suspension / ST / <3 on entry day -> skipped, no deferral).
#  exit : planned ent+10, deferred while suspended (not traded) or close-sealed limit-down
#         (dnS: traded & R<=-9.5% & Cf<=Lf*1.001), no cap, truncated at sample end e at forward-filled price.
# Arms (same seeds/picks engine, only handling changes):
#  A loose        : entry sealed allowed (sealed_excl=False) + exit booked at planned day regardless
#                   of dnS/suspension (forward-filled Cf) -- naive bookkeeping upper bound, non-executable.
#  B frozen       : existing handling verbatim (assert median @0.5% = 2.7307).
#  C strict       : entry also drops open-sealed (5604 def: O/Cf[t-1]-1>=9.5% & O>=Hf*0.999, traded);
#                   exit deferred also when close is at limit even if intraday low was lower
#                   (traded & R<=-9.5% any Lf relation) and ST-aware sealed limit-down:
#                   isST & date<2026-07-06 & R<=-4.5% & Cf<=Lf*1.001 (ST limit 5% in sample era;
#                   from 2026-07-06 ST limit is 10% so the 9.5% rule applies -- sample window
#                   2021-01-04..2026-11-30 straddles the change, handled by date switch).
#  D entry-strict only, E exit-strict only, F loose-entry only, G planned-exit only (attribution).
# Queue fill probability at sealed prices / partial fills: unverified (no tick/queue data).
open_sealed = np.zeros((T, N), bool)
open_sealed[1:] = traded[1:] & np.isfinite(O[1:]) & (O[1:] > 0) & (O[1:]/Cf[:-1]-1 >= 0.095) & (O[1:] >= Hf[1:]*0.999)
st_era = np.array([d_ < '2026-07-06' for d_ in days])[:, None]
dnS_strict = dnS | (traded & (R <= -0.095)) | (traded & isST & st_era & (R <= -0.045) & (Cf <= Lf*1.001))
luS_st = traded & isST & st_era & (R >= 0.045) & (Cf >= Hf*0.999)  # audit only: entry ST excluded by elig
cands_frozen = cand_lists62(mask_base, elig_base, sealed_excl=True)
cands_loose = cand_lists62(mask_base, elig_base, sealed_excl=False)
cands_strict = {t: np.array([i for i in ii if not open_sealed[t, i]]) for t, ii in cands_frozen.items()}
cands_strict = {t: ii for t, ii in cands_strict.items() if len(ii)}
print(f'pool loose={pool_count(cands_loose)} frozen={pool_count(cands_frozen)} strict={pool_count(cands_strict)}')
print(f'entry close-sealed excluded={pool_count(cands_loose)-pool_count(cands_frozen)} '
      f'open-sealed residual in frozen pool={pool_count(cands_frozen)-pool_count(cands_strict)}')
# funnel audit: signal-day mask names dropped on entry day by reason (burst days excluded as frozen)
sig = drop_susp = drop_elig = drop_sealed = 0
for t in range(s, e):
    if int(mask_base[t-1].sum()) > 20: continue
    ii = np.where(mask_base[t-1])[0]; sig += len(ii)
    for i in ii:
        if not traded[t, i]: drop_susp += 1
        elif not elig_base[t, i]: drop_elig += 1
        elif luS[t, i]: drop_sealed += 1
print(f'signal names (non-burst)={sig} entry-drop suspension/not-traded={drop_susp} elig(ST/<3/etc)={drop_elig} close-sealed={drop_sealed} kept={sig-drop_susp-drop_elig-drop_sealed}')
print(f'ST-era sealed cells: luS_st={int(luS_st[s:e+1].sum())} dnS_strict extra vs dnS={int((dnS_strict & ~dnS)[s:e+1].sum())} '
      f'(of which ST 5% leg={int((traded & isST & st_era & (R<=-0.045) & (Cf<=Lf*1.001) & ~dnS)[s:e+1].sum())})')

def run_arm(seed, cands, cost, exit_mode):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    def can_exit(t, i):
        if exit_mode == 'planned': return True
        if exit_mode == 'frozen': return traded[t, i] and not dnS[t, i]
        return traded[t, i] and not dnS_strict[t, i]  # strict
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (can_exit(t, i) or t == e):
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

def weekly_t(trades):
    wk = {}
    for en, i, fac, ex in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
def seg_prod(trades, y0, y1):
    # slot-weight log approximation as in prior tasks: sum log(fac)/8 over entries in segment
    return float(np.exp(sum(math.log(f) for en, i, f, ex in trades if y0 <= yrs[en] <= y1)/8))

ARMS = [('A_loose', cands_loose, 'planned'), ('B_frozen', cands_frozen, 'frozen'),
        ('C_strict', cands_strict, 'strict'), ('D_entry_strict', cands_strict, 'frozen'),
        ('E_exit_strict', cands_frozen, 'strict'), ('F_loose_entry', cands_loose, 'frozen'),
        ('G_planned_exit', cands_frozen, 'planned')]
res = {}
for name, cands, mode in ARMS:
    for cost in COSTS:
        terms, dds, ntr, defs, maxdef, alltr = [], [], [], [], [], []
        for seed in range(30):
            eq, tr = run_arm(seed, cands, cost, mode)
            terms.append(eq[-1]); ntr.append(len(tr)); alltr.append(tr)
            peak = np.maximum.accumulate(eq); dds.append(float(np.min(eq/peak-1)))
            d_ = [ex-(en+10) for en, i, f, ex in tr]
            defs.append(sum(1 for x in d_ if x > 0)); maxdef.append(max(d_) if d_ else 0)
        res[(name, cost)] = dict(terms=np.array(terms), dds=np.array(dds), ntr=np.array(ntr),
                                 defs=np.array(defs), maxdef=np.array(maxdef), trades=alltr)
    t5 = res[(name, 0.005)]['terms']
    print(f"{name}: term median 0.25/0.5/1% = {np.median(res[(name,0.0025)]['terms']):.4f}/"
          f"{np.median(t5):.4f}/{np.median(res[(name,0.01)]['terms']):.4f} "
          f"p10/p90@0.5={np.percentile(t5,10):.4f}/{np.percentile(t5,90):.4f} "
          f"trades_med={np.median(res[(name,0.005)]['ntr']):.0f} defer_med={np.median(res[(name,0.005)]['defs']):.0f} "
          f"maxdef_med={np.median(res[(name,0.005)]['maxdef']):.0f} dd_med={np.median(res[(name,0.005)]['dds']):.4f}", flush=True)
assert abs(np.median(res[('B_frozen', 0.005)]['terms']) - 2.7307) < 5e-4, 'frozen baseline not reproduced'
print('ASSERT frozen baseline 2.7307 reproduced')
base = res[('B_frozen', 0.005)]['terms']
for name, _, _ in ARMS:
    tt = res[(name, 0.005)]['terms']; ratio = tt/base
    print(f"PAIRED {name} vs frozen @0.5%: median_ratio={np.median(ratio):.4f} median_diff={np.median(tt-base):+.4f} "
          f"seeds_above={int((tt>base).sum())}/30 seeds_equal={int((np.abs(tt-base)<1e-12).sum())}/30")
# deferral anatomy on frozen arm @0.5% (pooled seeds): planned-day state + extra days
from collections import Counter
cnt = Counter(); extra = []
for tr in res[('B_frozen', 0.005)]['trades']:
    for en, i, f, ex in tr:
        pd_ = en+10
        if ex > pd_:
            extra.append(ex-pd_)
            cnt['susp_planned' if not traded[pd_, i] else 'dnS_planned'] += 1
        if ex == e and not (traded[e, i] and not dnS[e, i]): cnt['truncated_at_e'] += 1
print(f"frozen deferral anatomy pooled30: {dict(cnt)} extra_days median={np.median(extra) if extra else 0} "
      f"p90={np.percentile(extra,90) if extra else 0} max={max(extra) if extra else 0} n_deferred={len(extra)}")
cnt2 = Counter()
for tr in res[('C_strict', 0.005)]['trades']:
    for en, i, f, ex in tr:
        if ex > en+10: cnt2['deferred'] += 1
print(f"strict deferred pooled30={cnt2['deferred']} vs frozen pooled30={len(extra)}")
# sealed-entry trades actually taken in loose arm
sealed_taken = [sum(1 for en, i, f, ex in tr if luS[en, i]) for tr in res[('F_loose_entry', 0.005)]['trades']]
open_taken = [sum(1 for en, i, f, ex in tr if open_sealed[en, i]) for tr in res[('B_frozen', 0.005)]['trades']]
print(f"loose-entry sealed trades taken per seed median={np.median(sealed_taken)} mean={np.mean(sealed_taken):.2f} max={max(sealed_taken)}")
print(f"frozen open-sealed trades taken per seed median={np.median(open_taken)} mean={np.mean(open_taken):.2f} max={max(open_taken)}")
for name in ('A_loose', 'B_frozen', 'C_strict'):
    trs = res[(name, 0.005)]['trades']; terms = res[(name, 0.005)]['terms']
    med = int(np.argsort(terms)[15])
    nw, wt = weekly_t(trs[med])
    s1 = np.median([seg_prod(tr, 2021, 2023) for tr in trs]); s2 = np.median([seg_prod(tr, 2024, 2026) for tr in trs])
    yr = {y: round(float(np.median([seg_prod(tr, y, y) for tr in trs])), 4) for y in range(2021, 2027)}
    print(f"{name} median-seed weeks={nw} weekly_t={wt:+.2f} seg21-23={s1:.4f} seg24-26={s2:.4f} yearly={yr}")
print('formal_pass=0')
print(f'elapsed={time.time()-t0:.1f}s')
