#!/usr/bin/env python3
"""43 — pool split tradable: S9 main / S2 diagnostic (prereg 43_pool_split_tradable_prereg.md, frozen before running).
32's diagnostic: within S9/S2, the t+1 limit-up group has 10d hit 5.6-6.5% and mean net +8.2-8.4%,
but t+1 limit-up is post-entry info and a sealed limit-up close cannot be bought.
Tradable version: Friday close defines the pool; if the stock limit-ups on t+1,
buy at t+2 open; grid A holds 5 trading days from entry close, B holds to t+10 close,
C exits next open if no limit-up in the 3 days after entry, D exits next open on a -5% close stop.
Event returns are re-anchored at t+1 close (prereg); basket terminals are real money from t+2 open.
Paper only, no network, read-only. SHA gate: stop on mismatch.
"""
import hashlib, json
import numpy as np
from datetime import date, datetime

WORK = '/home/hatch/workspace/18w-work'
DATA = WORK + '/data'
CAPITAL = 10_000.0

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

EXP_CACHE_SHA = 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
EXP_BS_SHA = '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
got_cache = _sha(f'{DATA}/cache_full5_v2.npz')
got_bs = _sha(f'{WORK}/bs_aligned_v2.npz')
print(f'SHA cache_full5_v2.npz {got_cache}', flush=True)
print(f'SHA bs_aligned_v2.npz {got_bs}', flush=True)
assert got_cache == EXP_CACHE_SHA, 'cache SHA mismatch — STOP'
assert got_bs == EXP_BS_SHA, 'bs SHA mismatch — STOP'
print('SHA GATE PASSED', flush=True)

d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
assert main.all(), 'universe not all main-board — STOP'
print(f'v2 universe T={T} N={N} {days[0]}..{days[-1]}', flush=True)

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = [i for i, x in enumerate(days) if x == '2021-01-04'][0]
e = [i for i, x in enumerate(days) if x == '2026-11-30'][0]
LAST = T - 1
years = (date(2026, 12, 8) - date(2021, 1, 4)).days / 365.25

fri = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
entries = [t for t in fri if t >= 250 and t + 20 < T]
W = len(entries)
print(f'entries W={W} {days[entries[0]]}..{days[entries[-1]]}', flush=True)
ent = np.array(entries)
exits10 = [t + 10 for t in entries]
ret10 = Cf[exits10, :] / Cf[ent, :] - 1
ret10[~np.isfinite(ret10)] = np.nan

lu40 = np.zeros((W, N), dtype=np.int32)
ret20 = np.full((W, N), np.nan)
for w in range(W):
    f = entries[w]
    ss = R[f - 40:f, :]
    thr = np.where(isST[f - 40:f, :], 0.048, 0.095)
    lu40[w] = (ss >= thr).sum(axis=0)
    ret20[w] = Cf[f] / Cf[f - 20] - 1

buyable = np.zeros((W, N), dtype=bool)
for w in range(W):
    f, g = entries[w], exits10[w]
    buyable[w] = (np.isfinite(C[f]) & np.isfinite(C[g]) & (C[f] >= 3) & (~isST[f]))
BASE = buyable & (R[ent, :] < 0.095)
S2 = BASE & (lu40 >= 11)
S9 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)

en1 = ent + 1
R1 = R[en1, :]
thr1 = np.where(isST[en1, :], 0.048, 0.095)
t1_lu = R1 >= thr1
t1_finite = np.isfinite(C[en1, :])

def _hit(sel):
    r = ret10[sel]
    return int(sel.sum()), int((r >= 0.5).sum())

# ---- reproduction gate vs 31/32 (stop on any mismatch) ----
for nm, pool, exp_n, exp_h in (('BASE', BASE, 687993, 1519), ('S2', S2, 1402, 19), ('S9', S9, 7923, 97)):
    n, h = _hit(pool)
    print(f'REPRO {nm}: n={n} (exp {exp_n}) hit={h} (exp {exp_h})', flush=True)
    assert (n, h) == (exp_n, exp_h), f'{nm} reproduction mismatch — STOP'
for nm, pool, exp_n, exp_h in (('S2-LU', S2, 139, 9), ('S9-LU', S9, 717, 40)):
    sel = pool & t1_finite & t1_lu
    n, h = _hit(sel)
    print(f'REPRO {nm}: n={n} (exp {exp_n}) hit={h} (exp {exp_h})', flush=True)
    assert (n, h) == (exp_n, exp_h), f'{nm} reproduction mismatch — STOP'
print('REPRODUCTION CHECK PASSED (BASE/S2/S9 + LU groups match 31/32 exactly)', flush=True)

jdx = np.arange(N)

def defer_close(ex, limit=60):
    """ex: (N,) int array of target close-exit days; defer while close missing or limit-down."""
    ex = ex.copy()
    for _ in range(limit):
        bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
        if not bad.any(): break
        ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
    ok = (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
    return ex, ok

def defer_open(ex, limit=60):
    """ex: (N,) int array of target open-exit days; defer while open missing."""
    ex = ex.copy()
    for _ in range(limit):
        bad = ~np.isfinite(O[ex, jdx])
        if not bad.any(): break
        ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
    ok = (ex < T) & np.isfinite(O[ex, jdx])
    return ex, ok

def build_grid(pool, grid):
    """pool: (W,N) bool (S9 or S2). grid in A/B/C/D (A/B/C/D per prereg §4).
    Entry en=t+2 open for pool & t+1-limit-up rows only. Returns trade table per Friday.
    Trade dict: en, ex, kind ('close'/'open'), i, r_entry, r_anchor, yr, date, t1 (t+1 day idx)."""
    SIG = pool & t1_finite & t1_lu
    trades_by_day, funnel = {}, []
    n_sig = n_noopen = n_limdown = n_limup = n_exitvoid = n_lot0 = 0
    n_hold_lu = n_hold_plain = 0
    for w, t in enumerate(entries):
        sig = np.where(SIG[w])[0]
        n_sig += len(sig)
        en = t + 2
        if len(sig) == 0:
            trades_by_day[t] = []; funnel.append(dict(date=days[t], signals=0, buyable=0)); continue
        o = O[en]
        rel = o / C[t + 1] - 1  # open vs t+1 close (entry-day reference)
        entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
        n_noopen += int(np.sum(~np.isfinite(o[sig])))
        n_limdown += int(np.sum(np.isfinite(o[sig]) & (rel[sig] <= -0.095)))
        n_limup += int(np.sum(np.isfinite(o[sig]) & (rel[sig] >= 0.095)))
        # exit day/kind per candidate
        ex = np.full(N, -1, dtype=np.int32); kind = np.full(N, 'close', dtype=object)
        if grid == 'A':
            ex[:] = en + 5
        elif grid == 'B':
            ex[:] = t + 10
        elif grid == 'C':
            # limit-up on any of en+1..en+3 -> hold to en+5 close; else exit en+4 open
            lu3 = np.zeros(N, dtype=bool)
            for dd in (en + 1, en + 2, en + 3):
                thr_d = np.where(isST[dd], 0.048, 0.095)
                lu3 |= (R[dd] >= thr_d)
            ex[:] = np.where(lu3, en + 5, en + 4)
            kind[:] = np.where(lu3, 'close', 'open')
            n_hold_lu += int(lu3[sig].sum()); n_hold_plain += int((~lu3[sig]).sum())
        elif grid == 'D':
            # first close in en..en+5 below entry*0.95 -> exit next open; else en+5 close
            trig = np.full(N, -1, dtype=np.int32)
            for dd in range(en, en + 6):
                hit = (trig < 0) & np.isfinite(C[dd]) & (C[dd] < 0.95 * o)
                trig = np.where(hit, dd, trig)
            has_trig = trig >= 0
            ex[:] = np.where(has_trig, trig + 1, en + 5)
            kind[:] = np.where(has_trig, 'open', 'close')
        # defer per kind
        ok = np.zeros(N, dtype=bool)
        ex_c, ok_c = defer_close(np.where(kind == 'close', ex, en + 5))
        ex_o, ok_o = defer_open(np.where(kind == 'open', ex, en + 4))
        ex = np.where(kind == 'close', ex_c, ex_o)
        ok = np.where(kind == 'close', ok_c, ok_o)
        ok &= entry_ok
        n_exitvoid += int(np.sum(entry_ok[sig] & ~ok[sig]))
        day_trades = []
        for i in sig:
            if not ok[i]: continue
            ep = O[en, i]
            if not np.isfinite(ep) or ep <= 0: continue
            sh = int(CAPITAL // (ep * 100)) * 100
            if sh <= 0:
                n_lot0 += 1; continue
            f = sh * ep / CAPITAL
            xp = C[ex[i], i] if kind[i] == 'close' else O[ex[i], i]
            day_trades.append(dict(en=int(en), ex=int(ex[i]), kind=str(kind[i]), i=int(i),
                                   sym=syms[i], f=float(f),
                                   r_entry=float(xp / ep - 1),
                                   r_anchor=float(xp / C[t + 1, i] - 1),
                                   ret10=float(ret10[w, i]),
                                   yr=int(yrs[t]), date=days[t], t1=int(t + 1)))
        trades_by_day[t] = day_trades
        funnel.append(dict(date=days[t], signals=int(len(sig)), buyable=len(day_trades)))
    n_ev = sum(len(v) for v in trades_by_day.values())
    n_days_ev = sum(1 for v in trades_by_day.values() if v)
    print(f'GRID {grid}: signals={n_sig} on {n_days_ev} days; buyable events={n_ev}; '
          f'entry skip no-open={n_noopen} limdown-open={n_limdown} limup-open={n_limup} '
          f'lot0={n_lot0} exit-void={n_exitvoid}', flush=True)
    return dict(trades=trades_by_day, funnel=funnel, n_sig=n_sig, n_ev=n_ev,
                n_days_ev=n_days_ev, n_noopen=n_noopen, n_limdown=n_limdown,
                n_limup=n_limup, n_lot0=n_lot0, n_exitvoid=n_exitvoid,
                n_hold_lu=n_hold_lu, n_hold_plain=n_hold_plain)

def build_control(pool):
    """Random control for grid A: same Friday calendar, random 1 from the POOL itself
    (no t+1 filter), same t+2-open entry and en+5-close exit. Tests the t+1 filter
    within the pool. Returns per-Friday candidate lists."""
    cand = {}
    n_c = 0
    for w, t in enumerate(entries):
        en = t + 2
        sig = np.where(pool[w])[0]
        if len(sig) == 0:
            cand[t] = []; continue
        o = O[en]
        rel = o / C[t + 1] - 1
        entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
        ex, ok = defer_close(np.full(N, en + 5, dtype=np.int32))
        ok &= entry_ok
        lst = []
        for i in sig:
            if not ok[i]: continue
            ep = O[en, i]
            if not np.isfinite(ep) or ep <= 0: continue
            sh = int(CAPITAL // (ep * 100)) * 100
            if sh <= 0: continue
            lst.append(dict(en=int(en), ex=int(ex[i]), kind='close', i=int(i), sym=syms[i],
                            f=float(sh * ep / CAPITAL),
                            r_entry=float(C[ex[i], i] / ep - 1),
                            r_anchor=float(C[ex[i], i] / C[t + 1, i] - 1),
                            ret10=float(ret10[w, i]), yr=int(yrs[t]), date=days[t], t1=int(t + 1)))
        cand[t] = lst; n_c += len(lst)
    print(f'CONTROL candidates total={n_c} on {sum(1 for v in cand.values() if v)} days', flush=True)
    return cand

def lot_check(trades):
    return [tr for tr in trades if tr['f'] > 0]

def max_dd(eq):
    peak = np.maximum.accumulate(eq)
    return float((eq / np.maximum(peak, 1e-12) - 1).min())

def seg_terms(runs, cost):
    out = {}
    for name, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = []
        for r in runs:
            fac = [1 + t['f'] * (t['r_entry'] - cost) for t in r['trades'] if m(t['yr'])]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        out[name] = dict(median=round(float(np.nanmedian(vals)), 4),
                         p10=round(float(np.nanpercentile(vals, 10)), 4),
                         p90=round(float(np.nanpercentile(vals, 90)), 4),
                         n_median=int(np.nanmedian([sum(1 for t in r['trades'] if m(t['yr'])) for r in runs])))
    return out

def summarize(name, runs, cost):
    terms = np.array([r['terminal'] for r in runs])
    med = int(np.argsort(terms)[15])
    mrun = runs[med]; tr = mrun['trades']
    rs = np.array([t['r_entry'] for t in tr]) if tr else np.array([])
    n_hold0 = [sum(1 for t in r['trades'] if t['ex'] - t['en'] == 0) for r in runs]
    return dict(rule=name, cost=cost,
                n_trades_median=int(np.median([len(r['trades']) for r in runs])),
                n_hold0_median=int(np.median(n_hold0)), n_hold0_total=int(sum(n_hold0)),
                hold_min=int(min(t['ex'] - t['en'] for t in tr)) if tr else None,
                hold_max=int(max(t['ex'] - t['en'] for t in tr)) if tr else None,
                terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                annualized_median=round(float(np.median(terms) ** (1 / years) - 1), 4) if np.median(terms) > 0 else None,
                max_dd_median=round(float(np.median([max_dd(r['eq']) for r in runs])), 4),
                win_gross=round(float(np.mean(rs > 0)), 3) if len(rs) else None,
                mean_trade_gross=round(float(np.mean(rs)), 4) if len(rs) else None,
                median_trade_gross=round(float(np.median(rs)), 4) if len(rs) else None,
                segments=seg_terms(runs, cost))

def bootstrap_p10(runs, cost, n_boot=500, seed0=20261211):
    rng = np.random.default_rng(seed0)
    terms = []
    for r in runs:
        tr = r['trades']
        if not tr: continue
        fac = np.array([1 + t['f'] * (t['r_entry'] - cost) for t in tr])
        idx = rng.integers(0, len(fac), size=(n_boot, len(fac)))
        terms.extend(np.prod(fac[idx], axis=1).tolist())
    terms = np.array(terms)
    return dict(n_boot=int(len(terms)), p10=round(float(np.percentile(terms, 10)), 4),
                median=round(float(np.median(terms)), 4),
                frac_lt_1=round(float(np.mean(terms < 1)), 4))

def event_stats(trades, cost, lab, key):
    rs = np.array([t[key] - cost for t in trades]) if trades else np.array([])
    y = np.array([t['yr'] for t in trades]) if trades else np.array([])
    def _seg(mask):
        a = rs[mask] if len(rs) else np.array([])
        return dict(n=int(mask.sum()), mean_net=round(float(np.mean(a)), 4) if len(a) else None,
                    med_net=round(float(np.median(a)), 4) if len(a) else None,
                    hit=round(float(np.mean(a > 0)), 3) if len(a) else None)
    out = dict(label=lab, key=key, n=len(trades),
               mean_net=round(float(np.mean(rs)), 4) if len(rs) else None,
               med_net=round(float(np.median(rs)), 4) if len(rs) else None,
               hit_net_pos=round(float(np.mean(rs > 0)), 3) if len(rs) else None,
               hold_min=int(min(t['ex'] - t['en'] for t in trades)) if trades else None,
               hold_max=int(max(t['ex'] - t['en'] for t in trades)) if trades else None,
               hit10_friday_anchor=round(float(np.mean([t['ret10'] >= 0.5 for t in trades])), 4) if trades else None,
               seg_21_23=_seg(y <= 2023) if len(y) else None,
               seg_24_26=_seg(y >= 2024) if len(y) else None)
    print(f"EVENT {lab} [{key}]: n={out['n']} mean_net={out['mean_net']} med_net={out['med_net']} "
          f"hit={out['hit_net_pos']} hold {out['hold_min']}..{out['hold_max']}d "
          f"hit10_fri={out['hit10_friday_anchor']}", flush=True)
    return out

def run_basket(cand_by_day, seed, cost, entry_price_col='open'):
    rng = np.random.default_rng(seed)
    taken = []; free = entries[0]
    for t in entries:
        if t + 2 < free or t + 2 > LAST: continue
        cands = cand_by_day.get(t, [])
        if not cands: continue
        tr = dict(cands[int(rng.integers(len(cands)))])
        assert tr['ex'] > tr['en']
        taken.append(tr)
        free = tr['ex'] + 1
    eq = np.ones(LAST - s + 1); cap = 1.0; ti = 0; cur = None
    for tt in range(s, LAST + 1):
        while ti < len(taken) and taken[ti]['en'] == tt:
            cur = (taken[ti], cap); ti += 1
        if cur is not None:
            z, base = cur
            if tt <= z['ex']:
                ep = O[z['en'], z['i']]
                eq[tt - s] = base * (1 - z['f'] + z['f'] * Cf[tt, z['i']] / ep)
                if tt == z['ex']:
                    cap = base * (1 + z['f'] * (z['r_entry'] - cost)); eq[tt - s] = cap; cur = None
            else:
                cur = None; eq[tt - s] = cap
        else:
            eq[tt - s] = cap
    return dict(terminal=float(eq[-1]), eq=eq, trades=taken)

def run_pool(pool, pool_name, main_grid='A'):
    out = {}
    grids = {}
    for g in ('A', 'B', 'C', 'D'):
        grids[g] = build_grid(pool, g)
        ev_trades = [tr for v in grids[g]['trades'].values() for tr in v]
        assert all(tr['ex'] - tr['en'] >= 1 for tr in ev_trades), f'{pool_name}{g} T+1 violation'
        ev_anchor = event_stats(ev_trades, 0.005, f'{pool_name} grid {g}', 'r_anchor')
        ev_entry = event_stats(ev_trades, 0.005, f'{pool_name} grid {g}', 'r_entry')
        runs = [run_basket(grids[g]['trades'], sd, 0.005) for sd in range(30)]
        sm = summarize(f'{pool_name} grid {g} basket 0.5%', runs, 0.005)
        sm['bootstrap_median_seed'] = bootstrap_p10(runs, 0.005)
        print(f"BASKET {pool_name}{g} main 0.5%: median {sm['terminal_median']} p10 {sm['terminal_p10']} "
              f"p90 {sm['terminal_p90']} n={sm['n_trades_median']} hold {sm['hold_min']}..{sm['hold_max']}d "
              f"win={sm['win_gross']} seg {sm['segments']['21-23']['median']}/{sm['segments']['24-26']['median']} "
              f"maxDD {sm['max_dd_median']} boot_p10 {sm['bootstrap_median_seed']['p10']}", flush=True)
        out[g] = dict(funnel_totals={k: grids[g][k] for k in
                                     ('n_sig', 'n_ev', 'n_days_ev', 'n_noopen', 'n_limdown', 'n_limup',
                                      'n_lot0', 'n_exitvoid', 'n_hold_lu', 'n_hold_plain')},
                      funnel=grids[g]['funnel'], event_anchor=ev_anchor, event_entry=ev_entry,
                      basket_main=sm)
        if g == main_grid:
            # random control (same pool, no t+1 filter, same t+2-open / en+5-close)
            ctrl_cand = build_control(pool)
            runs_ctrl = [run_basket(ctrl_cand, 1000 + sd, 0.005) for sd in range(30)]
            ctrl = summarize(f'{pool_name} RANDOM control (pool, no t+1 filter) basket 0.5%', runs_ctrl, 0.005)
            print(f"BASKET {pool_name}{g} random 0.5%: median {ctrl['terminal_median']} p10 {ctrl['terminal_p10']} "
                  f"n={ctrl['n_trades_median']} seg "
                  f"{ctrl['segments']['21-23']['median']}/{ctrl['segments']['24-26']['median']}", flush=True)
            rand_inc = round(float(sm['terminal_median'] - ctrl['terminal_median']), 4)
            s21 = sm['segments']['21-23']['median']; s24 = sm['segments']['24-26']['median']
            boot10 = sm['bootstrap_median_seed']['p10']
            verdict = dict(
                median_gt_144=bool(sm['terminal_median'] > 1.44),
                both_segments_gt_1=bool(s21 > 1 and s24 > 1),
                p10_gt_1=bool(sm['terminal_p10'] > 1.0),
                random_increment=rand_inc,
                random_increment_gt_02=bool(rand_inc > 0.2),
                bootstrap_p10=boot10,
                bootstrap_p10_gt_1=bool(boot10 > 1.0),
                event_anchor_mean_gt_0=bool(ev_anchor['mean_net'] is not None and ev_anchor['mean_net'] > 0),
                event_anchor_median_ge_0=bool(ev_anchor['med_net'] is not None and ev_anchor['med_net'] >= 0),
                passes_all_five=bool(sm['terminal_median'] > 1.44 and s21 > 1 and s24 > 1
                                     and sm['terminal_p10'] > 1.0 and rand_inc > 0.2 and boot10 > 1.0),
                passes_all_five_plus_event=bool(sm['terminal_median'] > 1.44 and s21 > 1 and s24 > 1
                                                and sm['terminal_p10'] > 1.0 and rand_inc > 0.2 and boot10 > 1.0
                                                and ev_anchor['mean_net'] > 0 and ev_anchor['med_net'] >= 0))
            print(f'VERDICT {pool_name}{g}:', json.dumps(verdict, ensure_ascii=False), flush=True)
            out[g]['basket_random_control'] = ctrl
            out[g]['random_increment'] = rand_inc
            out[g]['verdict'] = verdict
            # cost sensitivity diagnostic (grid A only): 0.25% / 1%
            for cst in (0.0025, 0.01):
                runs_c = [run_basket(grids[g]['trades'], sd, cst) for sd in range(30)]
                sm_c = summarize(f'{pool_name} grid {g} basket {cst:.2%}', runs_c, cst)
                print(f"COST {pool_name}{g} {cst:.2%}: median {sm_c['terminal_median']} p10 {sm_c['terminal_p10']} "
                      f"seg {sm_c['segments']['21-23']['median']}/{sm_c['segments']['24-26']['median']}", flush=True)
                out[g][f'basket_cost_{cst}'] = sm_c
    return out

res_s9 = run_pool(S9, 'S9', main_grid='A')
res_s2 = run_pool(S2, 'S2', main_grid='A')

out = dict(
    meta=dict(source='32 pool split diagnostic (rush-next-3-poolsplit.md): S9 t+1-LU group hit 5.579% mean net +8.37%, S2 t+1-LU hit 6.475% mean net +8.18%, Friday-close anchored, post-entry info only',
              window=['2021-01-04', '2026-11-30'], data_end='2026-12-08', years=round(years, 2),
              capital=10000, cost_flat_main=0.005,
              pools='identical to 31/32: Friday entries t>=250, t+20<T, 243 weeks 2021-10-15..2026-11-06; BASE finite C[t], C[t+10], C[t]>=3, not ST at t, R[t]<0.095; S9 lu40>=6 & ret20>=0; S2 lu40>=11; reproduction gate BASE 687993/1519, S2 1402/19, S9 7923/97, S2-LU 139/9, S9-LU 717/40 — all asserted, must match exactly',
              signal='Friday close pool membership (S9/S2) + t+1 limit-up (R[t+1]>=thr1, thr1=isST[t+1]?0.048:0.095); only t+1-LU rows are traded',
              entry='t+2 open; skip if no open or open vs t+1 close <=-9.5% or >=+9.5% (sealed limit-down/up open); 100-share lots',
              exit='A: en+5 close; B: t+10 close; C: limit-up on any of en+1..en+3 -> en+5 close, else en+4 open; D: first close in en..en+5 below entry*0.95 -> next open, else en+5 close. Close exits defer on missing/limit-down close (max +60d, else void); open exits defer on missing open (max +60d, else void)',
              returns='event layer re-anchored at t+1 close: r_anchor=C[ex]/C[t+1]-1 (net of 0.5%); basket terminals are real money from t+2 open entry (r_entry); 10d+50% hit still Friday-close anchored (diagnostic only)',
              basket='single stock/Friday, seeds 0..29, free=ex+1, equity to 2026-12-08',
              random_control='same Friday calendar, random 1 from the SAME pool (no t+1 filter), same t+2-open entry and en+5-close exit, seeds 1000+seed — measures the t+1 filter increment within the pool',
              bootstrap='500/seed x30, rng seed 20261211 (15,000 terminals)',
              universe='cache_full5_v2.npz (1500,3446) sha d302e4b9…1f1f605; bs_aligned_v2.npz sha 9da1f181…863acf',
              prereg='43_pool_split_tradable_prereg.md',
              omitted='t+1-close buy (sealed, not executable), Friday-close buy (direction already falsified by 32), threshold neighbourhoods, cost sensitivity beyond A-grid 0.25%/1% diagnostic, seeds 30-59',
              trial_count=dict(new_grids=10, note='S9 A/B/C/D + S2 A/B/C/D + 2 random controls; bootstrap 2 groups; cost diagnostics 2 (S9-A only)')),
    S9=res_s9, S2=res_s2)
with open(f'{WORK}/43_pool_split_tradable.json', 'w') as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print('\nDONE 43 — results saved 43_pool_split_tradable.json', flush=True)
