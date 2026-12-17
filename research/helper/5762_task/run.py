#!/usr/bin/env python3
"""5762 turnover & holding-days distribution of strongest candidate 62 frozen
(hold 10 trading days, 8 slots, burst-day skip, >=3 yuan, 30 seeds).
Engine head verbatim 5759/5755 (SHA gate, v2 window); ledger re-run records per-trade
entry/exit/slot/entry-capital/gross-return. Holding days = exit index - entry index
(trading days; nominal 10, deferral past 10 when exit day not traded or sealed
limit-down, <10 only end-of-window truncation). Annual turnover reported three ways:
round trips/year (portfolio and per slot), one-way notional turnover
0.5*(buy+sell gross notional)/mean NAV, gross traded/mean NAV.
Cost share of gross profit at 0.5% (and 0.25/1% sensitivity): sum(cost)/sum(gross PnL),
terminal drag 1-net/gross and (gross-net)/(gross-1). formal_pass=0.
"""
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

# ================= 5762: turnover / holding days / cost share =================
assert pool_count(cands_base) == 6258, pool_count(cands_base)
print(f'62 pool baseline={pool_count(cands_base)} window_days={e-s+1} years252={(e-s+1)/252:.4f}', flush=True)

def run_ledger(seed, cands, cost):
    """run62 verbatim selection/exit logic + ledger fields. rng stream identical."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    ent_cap = np.zeros(K); eq = np.zeros(e-s+1); trades = []
    hold_count = np.zeros(e-s+1, int)
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                trades.append(dict(seed=seed, slot=j, ent=int(ent[j]), ex=int(t), sym=int(i),
                                   ent_cap=float(ent_cap[j]), gross_r=float(r), fac=float(fac),
                                   sched_ex=int(exd[j])))
                cap[j] *= fac; hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; ent_cap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum(); hold_count[t-s] = int((hold >= 0).sum())
    return eq, trades, hold_count

def maxdd(eq):
    eq = np.asarray(eq, float); return float(np.min(eq/np.maximum.accumulate(eq)-1))
def weekly_t_nav(eq):
    lr = np.diff(np.log(eq)); wk = {}
    for k in range(1, len(eq)):
        y, w_, _ = dt.date.fromisoformat(days[s+k]).isocalendar()
        wk[(y, w_)] = wk.get((y, w_), 0.0) + lr[k-1]
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
def q(x, ps=(10, 50, 90)):
    x = np.asarray(x, float); return '/'.join(f'{np.percentile(x,p):.4f}' for p in ps)

# terminals at 3 cost tiers + gross (cost 0), same seeds/selection each tier
terms = {}; eqs_by_cost = {}
for cost in (0.0,) + COSTS:
    eqs = []
    for sd in range(30):
        eq, tr, _ = run_ledger(sd, cands_base, cost); eqs.append(eq)
    eqs = np.array(eqs); eqs_by_cost[cost] = eqs; terms[cost] = eqs[:, -1]
    dds = np.array([maxdd(eq) for eq in eqs])
    print(f'COST {cost:.2%} term_med={np.median(terms[cost]):.4f} p10/p90={q(terms[cost],(10,90))} '
          f'dd_med={np.median(dds):.4f} dd_p10/p90={q(dds,(10,90))}', flush=True)
assert abs(float(np.median(terms[0.005]))-2.7307) < 5e-5
print('ASSERT term_med@0.5%=2.7307 OK', flush=True)

# identity vs verbatim run62 @0.5%
ledgers = {}; eqs05 = {}; hold_counts = {}
for sd in range(30):
    eq, tr, hc = run_ledger(sd, cands_base, 0.005)
    eqb, trb = run62(sd, cands_base, 0.005)
    assert np.allclose(eq, eqb)
    assert [(x['ent'], x['sym'], x['fac'], x['ex']) for x in tr] == trb
    ledgers[sd] = tr; eqs05[sd] = eq; hold_counts[sd] = hc
print('ASSERT ledger identical to run62 (eq + ent/sym/fac/ex) all 30 seeds OK', flush=True)

all_tr = [x for sd in range(30) for x in ledgers[sd]]
hold_d = np.array([x['ex']-x['ent'] for x in all_tr], float)
cal_d = np.array([(dt.date.fromisoformat(days[x['ex']])-dt.date.fromisoformat(days[x['ent']])).days
                  for x in all_tr], float)
print(f'HOLD pooled n={len(all_tr)} trades_per_seed_med={np.median([len(ledgers[sd]) for sd in range(30)]):.0f} '
      f'mean={hold_d.mean():.4f} med={np.median(hold_d):.1f} p10/p90/p99={q(hold_d,(10,90,99))} '
      f'min={hold_d.min():.0f} max={hold_d.max():.0f}', flush=True)
for lab, m in [('eq10', hold_d == 10), ('gt10_deferred', hold_d > 10), ('lt10_end_trunc', hold_d < 10)]:
    print(f'HOLD_SHARE {lab} n={int(m.sum())} share={m.mean():.4f}', flush=True)
def_d = hold_d[hold_d > 10] - 10
if len(def_d):
    print(f'DEFER extra_days mean={def_d.mean():.4f} med={np.median(def_d):.1f} p90/p99={q(def_d,(90,99))} '
          f'max={def_d.max():.0f} dist=' +
          ' '.join(f'+{int(k)}:{int((def_d==k).sum())}' for k in sorted(set(def_d.tolist()))[:12]), flush=True)
# deferral reason on scheduled exit day (first blocked day)
reasons = {'not_traded': 0, 'sealed_limit_down': 0, 'both': 0}
for x in all_tr:
    if x['ex'] > x['sched_ex']:
        t, i = x['sched_ex'], x['sym']
        nt, dn = (not traded[t, i]), bool(dnS[t, i])
        reasons['both' if (nt and dn) else 'not_traded' if nt else 'sealed_limit_down'] += 1
print(f'DEFER_REASON sched_exit_day {reasons} total={sum(reasons.values())}', flush=True)
print(f'HOLD_CALENDAR mean={cal_d.mean():.4f} med={np.median(cal_d):.1f} p10/p90={q(cal_d,(10,90))} max={cal_d.max():.0f}', flush=True)
per_seed_mean = [np.mean([x['ex']-x['ent'] for x in ledgers[sd]]) for sd in range(30)]
print(f'HOLD per_seed_mean med={np.median(per_seed_mean):.4f} min={min(per_seed_mean):.4f} max={max(per_seed_mean):.4f}', flush=True)
hc_all = np.array([hold_counts[sd] for sd in range(30)], float)
print(f'OCCUPANCY hold_mean_med={np.median(hc_all.mean(axis=1)):.4f} idle_slot_share_med='
      f'{np.median(1-hc_all.mean(axis=1)/8):.4f} full_days_share_med={np.median((hc_all==8).mean(axis=1)):.4f} '
      f'empty_days_share={float((hc_all[0]==0).mean()):.4f}', flush=True)
# idle gap between exit and next entry, same slot (trading days; 0 = same-close re-entry)
gaps = []
for sd in range(30):
    for j in range(8):
        ts = sorted([x for x in ledgers[sd] if x['slot'] == j], key=lambda x: x['ent'])
        gaps += [b['ent']-a['ex'] for a, b in zip(ts, ts[1:])]
gaps = np.array(gaps, float)
print(f'IDLE_GAP n={len(gaps)} mean={gaps.mean():.4f} med={np.median(gaps):.1f} p90={np.percentile(gaps,90):.1f} '
      f'max={gaps.max():.0f} share0_same_close={(gaps==0).mean():.4f}', flush=True)

# turnover + cost share, per seed then median across seeds
yrs_win = (e-s+1)/252.0
def seed_stats(sd, cost):
    tr = ledgers[sd]; eq = eqs05[sd]
    buy = sum(x['ent_cap'] for x in tr)
    sell_gross = sum(x['ent_cap']*(1+x['gross_r']) for x in tr)
    gross_pnl = sum(x['ent_cap']*x['gross_r'] for x in tr)
    cost_amt = sum(x['ent_cap']*cost for x in tr)
    mean_nav = float(eq.mean())
    return dict(n=len(tr), rt_per_year=len(tr)/yrs_win, rt_per_slot_year=len(tr)/8/yrs_win,
                oneway_turn=(buy+sell_gross)/2/mean_nav/yrs_win,
                gross_turn=(buy+sell_gross)/mean_nav/yrs_win,
                buy_turn=buy/mean_nav/yrs_win, mean_nav=mean_nav,
                gross_pnl=gross_pnl, cost_amt=cost_amt,
                cost_over_grosspnl=cost_amt/gross_pnl if gross_pnl > 0 else float('nan'),
                mean_gross_r=float(np.mean([x['gross_r'] for x in tr])),
                med_gross_r=float(np.median([x['gross_r'] for x in tr])))
for cost in COSTS:
    ss = [seed_stats(sd, cost) for sd in range(30)]
    for k in ('n', 'rt_per_year', 'rt_per_slot_year', 'oneway_turn', 'gross_turn', 'buy_turn',
              'mean_nav', 'gross_pnl', 'cost_amt', 'cost_over_grosspnl', 'mean_gross_r', 'med_gross_r'):
        v = np.array([x[k] for x in ss], float)
        print(f'TURN cost={cost:.2%} {k} med={np.median(v):.4f} p10/p90={q(v,(10,90))}', flush=True)
    drag = 1 - terms[cost]/terms[0.0]
    share_term = (terms[0.0]-terms[cost])/(terms[0.0]-1)
    print(f'COSTSHARE cost={cost:.2%} terminal_drag_1-net/gross med={np.median(drag):.4f} p10/p90={q(drag,(10,90))} '
          f'(gross-net)/(gross-1) med={np.median(share_term):.4f} p10/p90={q(share_term,(10,90))} '
          f'gross_term_med={np.median(terms[0.0]):.4f}', flush=True)
print('NOTE cost in engine = flat fraction of entry capital per round trip (fac=1+r-cost); '
      'cost_amt = cost*entry_cap summed; gross_pnl uses same entry_cap weights (path-dependent, '
      'capital differs by cost tier in reality -- ledger weights are @0.5% path for all tiers, stated)')

# per-year: trades by entry year, holding, turnover, cost share (median across seeds)
print('YEAR_TABLE year trading_days entries_med exits_med hold_mean_med oneway_turn_ann_med cost_over_grosspnl_med nav_subprod_med@0.5%')
prev_end = None
for y in range(2021, 2027):
    idx = [t for t in range(s, e+1) if yrs[t] == y]
    nd = len(idx); ann = 252.0/nd
    ent_n, ex_n, hm, ow, cg = [], [], [], [], []
    for sd in range(30):
        tr = ledgers[sd]
        te = [x for x in tr if yrs[x['ent']] == y]; tx = [x for x in tr if yrs[x['ex']] == y]
        ent_n.append(len(te)); ex_n.append(len(tx))
        hm.append(np.mean([x['ex']-x['ent'] for x in tx]) if tx else np.nan)
        mean_nav_y = float(eqs05[sd][idx[0]-s:idx[-1]-s+1].mean())
        buy = sum(x['ent_cap'] for x in te); sell = sum(x['ent_cap']*(1+x['gross_r']) for x in tx)
        ow.append((buy+sell)/2/mean_nav_y*ann)
        gp = sum(x['ent_cap']*x['gross_r'] for x in tx); ca = sum(x['ent_cap']*0.005 for x in tx)
        cg.append(ca/gp if gp > 0 else np.nan)
    eqs = eqs_by_cost[0.005]; yend = idx[-1]
    start_val = np.ones(30) if prev_end is None else eqs[:, prev_end-s]
    sub = float(np.median(eqs[:, yend-s]/start_val)); prev_end = yend
    print(f'YEAR_TABLE {y} {nd} {np.median(ent_n):.0f} {np.median(ex_n):.0f} {np.nanmedian(hm):.4f} '
          f'{np.median(ow):.4f} {np.nanmedian(cg):.4f} {sub:.4f} costshare_neg_gross_seeds={int(np.isnan(cg).sum())}/30', flush=True)

ye23 = max(t for t in range(s, e+1) if yrs[t] == 2023)
for cost in (0.0, 0.005):
    eqs = eqs_by_cost[cost]
    print(f'SEG cost={cost:.2%} 21-23_med={np.median(eqs[:, ye23-s]):.4f} '
          f'24-26_med={np.median(eqs[:, -1]/eqs[:, ye23-s]):.4f}', flush=True)
ms = int(np.argsort(terms[0.005])[15])
nw, wt = weekly_t_nav(eqs05[ms])
print(f'WEEKLY median_seed={ms} weeks={nw} weekly_t={wt:+.2f} term={eqs05[ms][-1]:.4f} dd={maxdd(eqs05[ms]):.4f}', flush=True)
print('NOTE trials: 0 new rules; pure ledger accounting on frozen 62, cost tiers are sensitivities')
print('NOTE unverified: real commission/stamp/slippage split inside flat 0.5%, lot-size rounding, '
      'partial fills at close, borrow/dividend/tax; random control & rolling OOS not re-run here')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5762')
