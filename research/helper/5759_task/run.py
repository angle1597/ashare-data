#!/usr/bin/env python3
"""5759 overlay: 62 frozen idle slots hold broad-market proxy instead of cash.
Engine head verbatim 5755/5616/5601 (SHA gate, v2 window, 8 slots, burst-day skip, 30 seeds).
Local broad-ETF daily data check: none in v2 panel / cache (printed); proxy = PIT main-board
EW (members at prior close, daily rebalance, Rc capped), NOT an ETF, not live-tradable as-is.
Idle = slot not holding after close exit/entry decisions; idle capital earns proxy return
close-to-close until entry close. Arms: cash base / overlay gross switch 0,0.05%,0.10% per leg /
overlay net-of-EW-turnover-cost proxy. Stock cost tiers 0.25/0.5/1%. formal_pass=0.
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


# ================= 5759: idle-slot broad proxy overlay =================
# ETF availability check (local only; no web fetch, no bypass)
ETF_CODES = ['510300','510500','159915','588000','512100','510050','159919','159855']
etf_in_panel = {c: [x for x in syms if c in x] for c in ETF_CODES}
cache_hits = [str(p) for p in (W/'ashare-data/cache/etf', W/'cache/etf') if p.exists()]
print(f'ETF_CHECK panel_hits={etf_in_panel} local_etf_cache_dirs={cache_hits} '
      f'panel_prefixes={sorted(set(x[2:5] for x in syms))}', flush=True)
print('ETF_CHECK verdict=no local broad-ETF daily series; use PIT main-board EW proxy, NOT ETF live', flush=True)

assert pool_count(cands_base) == 6258, pool_count(cands_base)
print(f'62 pool baseline={pool_count(cands_base)}', flush=True)

# PIT main-board EW proxy daily returns (5747 EW_ALL_PIT caliber):
# members = main & traded at close t-1 (known then), equal weight, drift, rebalance at close t.
# proxy_ret[t] is return close t-1 -> close t. Gross = before EW turnover cost;
# net basket = gross * (1 - 0.005*turnover_t), turnover = 0.5*sum|w_new-drift| (5747 formula).
proxy_ret = np.zeros(T); proxy_ret_net = np.zeros(T); ew_turn = np.zeros(T); ew_n = np.zeros(T, int)
def ew_target(t):
    idx = np.where(main & traded[t])[0]; w = np.zeros(N)
    if len(idx): w[idx] = 1.0/len(idx)
    return w, len(idx)
w, ew_n[s] = ew_target(s)
for t in range(s+1, e+1):
    r = float(w @ Rc[t]); drift = w*(1+Rc[t]); tot = drift.sum()
    drift = drift/tot if tot > 0 else drift
    w_new, ew_n[t] = ew_target(t)
    turn = 0.5*float(np.abs(w_new-drift).sum())
    proxy_ret[t] = r; ew_turn[t] = turn
    proxy_ret_net[t] = (1+r)*(1-0.005*turn)-1
    w = w_new
proxy_term = float(np.prod(1+proxy_ret[s+1:e+1]))
proxy_term_net = float(np.prod(1+proxy_ret_net[s+1:e+1])*(1-0.005*0.5))  # 5747 nav0 initial leg
proxy_nav = np.concatenate([[1.0], np.cumprod(1+proxy_ret[s+1:e+1])])
proxy_dd = float(np.min(proxy_nav/np.maximum.accumulate(proxy_nav)-1))
print(f'PROXY PIT_mainEW members_med={np.median(ew_n[s:e+1]):.0f} min={ew_n[s:e+1].min()} max={ew_n[s:e+1].max()} '
      f'gross_terminal={proxy_term:.4f} (5747 anchor 1.3427) net_basket_terminal={proxy_term_net:.4f} '
      f'(5747 anchor 1.2569) gross_maxdd={proxy_dd:.4f} turn_daily_med={np.median(ew_turn[s+1:e+1]):.4f} '
      f'turn_sum={ew_turn[s+1:e+1].sum():.2f}', flush=True)
assert abs(proxy_term-1.3427) < 5e-5 and abs(proxy_term_net-1.2569) < 5e-5

def run_overlay(seed, cands, cost, pret, switch):
    """run62 verbatim stock logic + idle slots earn pret close-to-close.
    State per slot: holding stock (cap=entry capital) or idle in proxy (idle_mark).
    Transitions at close: exit->re-enter same close = no proxy leg; exit->idle = buy leg;
    idle(prev close)->enter = sell leg; initial idle at s remaining idle = buy leg.
    Final close e: no liquidation leg charged (stated). switch=per-leg fraction.
    Returns eq, trades, idle stats."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); idle_mark = np.full(K, 1.0/K)
    hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    idle_slot_days = 0; idle_cap_share = []; hold_counts = []
    buy_legs = 0; sell_legs = 0; idle_spells = 0; idle_log = 0.0; hold_log = 0.0
    was_idle = np.ones(K, bool)  # before s close, no proxy held yet
    for t in range(s, e+1):
        if t > s:  # proxy return close t-1 -> t on slots idle at prev close
            n_idle_prev = int((hold < 0).sum())
            idle_log += n_idle_prev*math.log1p(pret[t]); hold_log += (K-n_idle_prev)*math.log1p(pret[t])
            idle_mark = np.where(hold < 0, idle_mark*(1+pret[t]), idle_mark)
        just_exited = np.zeros(K, bool)
        for j in range(K):  # exits (verbatim condition)
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t)))
                hold[j] = -1; idle_mark[j] = cap[j]; just_exited[j] = True
        entered = np.zeros(K, bool)
        if t < e and t in cands:  # entries (verbatim selection; rng stream identical to run62)
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    if not just_exited[j] and t > s:  # selling proxy held since prev close
                        idle_mark[j] *= (1-switch); sell_legs += 1
                    cap[j] = idle_mark[j]
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; entered[j] = True
        for j in range(K):  # newly idle at this close buys proxy (buy leg)
            if hold[j] < 0 and (just_exited[j] or t == s):
                idle_mark[j] *= (1-switch); buy_legs += 1
                if t < e: idle_spells += 1
        v = np.where(hold >= 0, cap, idle_mark).copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
        nh = int((hold >= 0).sum()); hold_counts.append(nh)
        idle_slot_days += (K-nh)
        idle_cap_share.append(float(sum(idle_mark[j] for j in range(K) if hold[j] < 0)/eq[t-s]))
    stats = dict(idle_slot_share=idle_slot_days/(K*(e-s+1)),
                 idle_cap_share_mean=float(np.mean(idle_cap_share)),
                 hold_mean=float(np.mean(hold_counts)),
                 empty_days_share=float(np.mean([h == 0 for h in hold_counts])),
                 full_days_share=float(np.mean([h == K for h in hold_counts])),
                 buy_legs=buy_legs, sell_legs=sell_legs, idle_spells=idle_spells,
                 idle_log_per_slot=idle_log/K, hold_log_per_slot=hold_log/K,
                 trades=len(trades))
    return eq, trades, stats

def maxdd(eq):
    eq = np.asarray(eq, float); return float(np.min(eq/np.maximum.accumulate(eq)-1))
def weekly_t_nav(eq):
    # weekly log-return t of NAV (week = ISO week of day, sum daily log ret within week)
    lr = np.diff(np.log(eq)); wk = {}
    for k in range(1, len(eq)):
        y, w_, _ = dt.date.fromisoformat(days[s+k]).isocalendar()
        wk[(y, w_)] = wk.get((y, w_), 0.0) + lr[k-1]
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))), x

ARMS = [('BASE_cash', np.zeros(T), 0.0),
        ('OVL_gross_sw0', proxy_ret, 0.0),
        ('OVL_gross_sw0.05pct', proxy_ret, 0.0005),
        ('OVL_gross_sw0.10pct', proxy_ret, 0.0010),
        ('OVL_netbasket_sw0', proxy_ret_net, 0.0)]
results = {}
for cost in COSTS:
    for name, pret, switch in ARMS:
        if cost != 0.005 and name not in ('BASE_cash', 'OVL_gross_sw0'):
            continue  # sensitivity arms at 0.5% only (stated)
        eqs, sts = [], []
        for sd in range(30):
            eq, tr, st = run_overlay(sd, cands_base, cost, pret, switch)
            eqs.append(eq); sts.append(st)
        eqs = np.array(eqs); terms = eqs[:, -1]
        dds = np.array([maxdd(eq) for eq in eqs])
        results[(cost, name)] = (eqs, terms, dds, sts)
        print(f'ARM cost={cost:.2%} {name} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
              f'p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} dd_p10={np.percentile(dds,10):.4f} '
              f'dd_p90={np.percentile(dds,90):.4f} trades_med={np.median([x["trades"] for x in sts]):.0f}', flush=True)

# identity / anchor asserts
base_eqs, base_terms, base_dds, base_sts = results[(0.005, 'BASE_cash')]
assert abs(float(np.median(base_terms))-2.7307) < 5e-5, np.median(base_terms)
for sd in range(30):  # overlay with zero proxy return & zero switch == base, trade-identical
    eq0, tr0, _ = run_overlay(sd, cands_base, 0.005, np.zeros(T), 0.0)
    eqb, trb = run62(sd, cands_base, 0.005)
    assert np.allclose(eq0, eqb) and tr0 == trb
print('ASSERT base_med@0.5%=2.7307 and zero-proxy overlay identical to run62 all 30 seeds OK', flush=True)

st = base_sts
for k in ('idle_slot_share','idle_cap_share_mean','hold_mean','empty_days_share','full_days_share',
          'buy_legs','sell_legs','idle_spells'):
    v = np.array([x[k] for x in st], float)
    print(f'IDLE {k} med={np.median(v):.4f} min={v.min():.4f} max={v.max():.4f}', flush=True)

# paired overlay vs base @0.5%
for name in ('OVL_gross_sw0','OVL_gross_sw0.05pct','OVL_gross_sw0.10pct','OVL_netbasket_sw0'):
    eqs, terms, dds, _ = results[(0.005, name)]
    ratio = terms/base_terms; ddd = dds-base_dds
    print(f'PAIRED {name} term_ratio_med={np.median(ratio):.4f} ratio_p10={np.percentile(ratio,10):.4f} '
          f'ratio_p90={np.percentile(ratio,90):.4f} seeds_ratio_gt1={int((ratio>1).sum())}/30 '
          f'dd_diff_med={np.median(ddd):+.4f} dd_worse_seeds={int((ddd<0).sum())}/30', flush=True)

# timing decomposition: proxy log return accumulated on idle vs holding slot-days (gross arm)
gross_sts = results[(0.005, 'OVL_gross_sw0')][3]
for k in ('idle_log_per_slot','hold_log_per_slot'):
    v = np.array([x[k] for x in gross_sts], float)
    print(f'TIMING {k} med={np.median(v):+.4f} min={v.min():+.4f} max={v.max():+.4f}', flush=True)
print(f'TIMING proxy_log_total={math.log(proxy_term):+.4f} idle_share_of_log_med='
      f'{np.median([x["idle_log_per_slot"] for x in gross_sts])/math.log(proxy_term):+.4f} '
      f'log_ratio_med={np.median(np.log(results[(0.005,"OVL_gross_sw0")][1]/base_terms)):+.4f}', flush=True)

# segments / yearly NAV sub-multiples @0.5% (median seed-set ratio to period start)
ye23 = max(t for t in range(s, e+1) if yrs[t] == 2023)
for name in ('BASE_cash','OVL_gross_sw0','OVL_netbasket_sw0'):
    eqs = results[(0.005, name)][0]
    seg1 = np.median(eqs[:, ye23-s]); seg2 = np.median(eqs[:, -1]/eqs[:, ye23-s])
    print(f'SEG {name} 21-23_med={seg1:.4f} 24-26_med={seg2:.4f}', flush=True)
    prev_end = None; line = []
    for y in range(2021, 2027):
        yend = max(t for t in range(s, e+1) if yrs[t] == y)
        start_val = np.ones(30) if prev_end is None else eqs[:, prev_end-s]
        line.append(f'{y}:{np.median(eqs[:, yend-s]/start_val):.4f}')
        prev_end = yend
    print(f'YEAR {name} ' + ' '.join(line), flush=True)
# proxy-alone segments/yearly for context
print(f'SEG PROXY_gross 21-23={proxy_nav[ye23-s]:.4f} 24-26={proxy_nav[-1]/proxy_nav[ye23-s]:.4f}', flush=True)

# weekly t: base vs overlay (median seed by base terminal) + paired weekly diff t
ms = int(np.argsort(base_terms)[15])
for name in ('BASE_cash','OVL_gross_sw0','OVL_netbasket_sw0'):
    eq = results[(0.005, name)][0][ms]
    nw, wt, _ = weekly_t_nav(eq)
    print(f'WEEKLY {name} median_seed={ms} weeks={nw} weekly_t={wt:+.2f} term={eq[-1]:.4f} dd={maxdd(eq):.4f}', flush=True)
_, _, xb = weekly_t_nav(base_eqs[ms]); _, _, xo = weekly_t_nav(results[(0.005,'OVL_gross_sw0')][0][ms])
diff = xo-xb
print(f'WEEKLY_DIFF ovl_gross-base median_seed weeks={len(diff)} mean_logdiff={diff.mean():+.5f} '
      f't={diff.mean()/(diff.std(ddof=1)/math.sqrt(len(diff))):+.2f} pos_weeks={int((diff>0).sum())}/{len(diff)}', flush=True)
# idle-day proxy return sign (when idle capital actually exposed, median seed schedule approx via all days)
print(f'PROXY_DAYS up_share={float((proxy_ret[s+1:e+1]>0).mean()):.4f} worst_day={proxy_ret[s+1:e+1].min():.4f} '
      f'best_day={proxy_ret[s+1:e+1].max():.4f}', flush=True)
print('NOTE proxy is PIT main-board EW daily-rebalanced index-like series, NOT a broad ETF: '
      'no ETF premium/discount, tracking error, management fee, lot size, T+1 sell restriction, '
      'dividend/tax treatment verified (unverified); gross arm is upper bound, net-basket arm '
      'charges literal EW turnover at 0.5% as lower sensitivity, neither is ETF live performance')
print('NOTE trials: 1 overlay rule on frozen 62; switch-cost 3 levels + net-basket = sensitivities, no threshold scan, no new candidate')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5759')
